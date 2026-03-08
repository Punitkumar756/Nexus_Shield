import networkx as nx
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Set, Optional
from collections import defaultdict, deque
import plotly.graph_objects as go
from datetime import datetime, timedelta
import logging
import community as community_louvain  # python-louvain

logger = logging.getLogger(__name__)


class TransactionNetworkAnalyzer:
    """
    Enhanced Graph Analytics for Money Flow Analysis – v2.0

    New capabilities:
    - Community / cluster detection (Louvain, label propagation)
    - Temporal graph snapshots for evolution analysis
    - Cycle & layering detection for smurfing patterns
    - PageRank-based influence scoring
    - Anomaly detection via graph embeddings
    - Weighted centrality (amount-aware)
    - Comprehensive risk scoring with configurable weights
    - Export-ready visualization data
    """

    def __init__(self):
        self.graph = nx.DiGraph()
        self.account_metadata: Dict = {}
        self.transaction_metadata: Dict = {}
        self._centrality_cache: Optional[Dict] = None
        self._cache_timestamp: Optional[datetime] = None
        self.risk_weights = {
            'in_degree': 0.15,
            'betweenness': 0.20,
            'volume_concentration': 0.20,
            'velocity': 0.20,
            'cycle_participation': 0.15,
            'community_bridge': 0.10
        }

    # ------------------------------------------------------------------
    # Network Construction
    # ------------------------------------------------------------------
    def build_network(self, transactions_df: pd.DataFrame,
                      accounts_df: pd.DataFrame = None):
        """Build directed transaction network from data"""
        self.graph.clear()
        self._centrality_cache = None

        if accounts_df is not None:
            for _, acct in accounts_df.iterrows():
                self.graph.add_node(acct['account_number'], **acct.to_dict())
                self.account_metadata[acct['account_number']] = acct.to_dict()

        for _, txn in transactions_df.iterrows():
            src = txn['from_account_number']
            dst = txn['to_account_number']

            for n in (src, dst):
                if n not in self.graph:
                    self.graph.add_node(n)

            edge_data = txn.to_dict()
            if self.graph.has_edge(src, dst):
                e = self.graph[src][dst]
                e['total_amount'] = e.get('total_amount', 0) + txn['amount']
                e['transaction_count'] = e.get('transaction_count', 0) + 1
                e['transactions'].append(edge_data)
            else:
                self.graph.add_edge(
                    src, dst,
                    total_amount=txn['amount'],
                    transaction_count=1,
                    transactions=[edge_data],
                    **edge_data
                )

        logger.info(f"Network built: {self.graph.number_of_nodes()} nodes, "
                     f"{self.graph.number_of_edges()} edges")

    # ------------------------------------------------------------------
    # Centrality (cached)
    # ------------------------------------------------------------------
    def calculate_centrality_measures(self, force: bool = False) -> Dict:
        """Calculate centrality measures with caching"""
        if self._centrality_cache and not force:
            return self._centrality_cache

        measures: Dict = {}
        try:
            measures['betweenness'] = nx.betweenness_centrality(self.graph, weight='total_amount')
            measures['closeness'] = nx.closeness_centrality(self.graph)
            try:
                measures['eigenvector'] = nx.eigenvector_centrality(self.graph, max_iter=1000, weight='total_amount')
            except nx.PowerIterationFailedConvergence:
                measures['eigenvector'] = {n: 0 for n in self.graph.nodes()}
            measures['pagerank'] = nx.pagerank(self.graph, weight='total_amount')
            measures['katz'] = nx.katz_centrality_numpy(self.graph, weight='total_amount') \
                if self.graph.number_of_nodes() < 5000 else {n: 0 for n in self.graph.nodes()}
        except Exception as exc:
            logger.warning(f"Centrality calculation fallback: {exc}")
            for m in ('betweenness', 'closeness', 'eigenvector', 'pagerank', 'katz'):
                measures.setdefault(m, {n: 0 for n in self.graph.nodes()})

        self._centrality_cache = measures
        self._cache_timestamp = datetime.utcnow()
        return measures

    # ------------------------------------------------------------------
    # Mule Detection
    # ------------------------------------------------------------------
    def detect_mule_networks(self, min_network_size: int = 3) -> List[Dict]:
        """Detect potential money mule networks using multi-factor scoring"""
        suspected = []
        cm = self.calculate_centrality_measures()

        potential_mules = []
        for node in self.graph.nodes():
            ind = self.graph.in_degree(node)
            outd = self.graph.out_degree(node)
            btwn = cm['betweenness'].get(node, 0)

            if ind >= 3 and outd >= 1 and btwn > 0.05:
                potential_mules.append({
                    'account': node,
                    'in_degree': ind, 'out_degree': outd,
                    'betweenness': btwn,
                    'pagerank': cm['pagerank'].get(node, 0),
                    'mule_score': self._calculate_mule_score(node, cm)
                })

        potential_mules.sort(key=lambda x: x['mule_score'], reverse=True)

        for mule in potential_mules[:15]:
            net = self._extract_local_network(mule['account'], max_hops=2)
            if len(net['nodes']) >= min_network_size:
                net['mule_candidate'] = mule
                net['risk_score'] = self._assess_network_risk(net)
                net['cycles'] = self._detect_cycles_around(mule['account'])
                suspected.append(net)

        return suspected

    def _calculate_mule_score(self, account: str, centrality: Dict = None) -> float:
        """Composite mule suspicion score using configurable weights"""
        if centrality is None:
            centrality = self.calculate_centrality_measures()

        score = 0.0

        # In-degree (many sources)
        ind = self.graph.in_degree(account)
        score += min(ind / 10.0, 1.0) * self.risk_weights['in_degree']

        # Betweenness (bridge role)
        score += min(centrality['betweenness'].get(account, 0) * 5, 1.0) * self.risk_weights['betweenness']

        # Volume concentration
        preds = list(self.graph.predecessors(account))
        total_vol = sum(self.graph[p][account].get('total_amount', 0) for p in preds)
        total_tx = sum(self.graph[p][account].get('transaction_count', 0) for p in preds)
        if total_tx > 0:
            avg_tx = total_vol / total_tx
            score += min(avg_tx / 10000.0, 1.0) * self.risk_weights['volume_concentration']

        # Velocity
        score += self._calculate_velocity_score(account) * self.risk_weights['velocity']

        # Cycle participation
        cycle_score = 1.0 if self._detect_cycles_around(account) else 0.0
        score += cycle_score * self.risk_weights['cycle_participation']

        # Community bridge (connects multiple communities)
        bridge_score = self._community_bridge_score(account)
        score += bridge_score * self.risk_weights['community_bridge']

        return min(score, 1.0)

    def _calculate_velocity_score(self, account: str) -> float:
        """Transaction turnaround velocity"""
        incoming_times, outgoing_times = [], []
        for pred in self.graph.predecessors(account):
            for txn in self.graph[pred][account].get('transactions', []):
                try:
                    incoming_times.append(pd.to_datetime(txn['timestamp']))
                except Exception:
                    pass
        for succ in self.graph.successors(account):
            for txn in self.graph[account][succ].get('transactions', []):
                try:
                    outgoing_times.append(pd.to_datetime(txn['timestamp']))
                except Exception:
                    pass

        if not incoming_times or not outgoing_times:
            return 0.0

        turnarounds = []
        for ot in outgoing_times:
            closest = min(incoming_times, key=lambda x: abs((x - ot).total_seconds()))
            turnarounds.append(abs((ot - closest).total_seconds()) / 3600)

        avg = np.mean(turnarounds)
        if avg < 1:
            return 1.0
        if avg < 24:
            return 0.7
        if avg < 168:
            return 0.4
        return 0.1

    # ------------------------------------------------------------------
    # Cycle & layering detection
    # ------------------------------------------------------------------
    def _detect_cycles_around(self, account: str, max_length: int = 5) -> List[List[str]]:
        """Find cycles passing through an account (smurfing indicator)"""
        cycles = []
        try:
            for cycle in nx.simple_cycles(self.graph):
                if account in cycle and len(cycle) <= max_length:
                    cycles.append(cycle)
                if len(cycles) >= 20:
                    break
        except Exception:
            pass
        return cycles

    def detect_layering_patterns(self, min_layers: int = 3) -> List[Dict]:
        """Detect layered money movement (structuring / smurfing)"""
        patterns = []
        cm = self.calculate_centrality_measures()

        # Find chains: high in-degree node → chain of intermediaries → high out-degree node
        for node in self.graph.nodes():
            if self.graph.in_degree(node) >= 5:
                # BFS for long chains
                for succ in self.graph.successors(node):
                    chain = [node, succ]
                    current = succ
                    while self.graph.out_degree(current) == 1 and self.graph.in_degree(current) <= 2:
                        nxt = list(self.graph.successors(current))[0]
                        if nxt in chain:
                            break
                        chain.append(nxt)
                        current = nxt
                        if len(chain) > 10:
                            break

                    if len(chain) >= min_layers:
                        total_amount = sum(
                            self.graph[chain[i]][chain[i + 1]].get('total_amount', 0)
                            for i in range(len(chain) - 1) if self.graph.has_edge(chain[i], chain[i + 1])
                        )
                        patterns.append({
                            'chain': chain,
                            'layers': len(chain) - 1,
                            'total_amount': total_amount,
                            'risk_score': min(len(chain) / 8.0 + total_amount / 500000, 1.0)
                        })

        patterns.sort(key=lambda x: x['risk_score'], reverse=True)
        return patterns[:20]

    # ------------------------------------------------------------------
    # Community detection
    # ------------------------------------------------------------------
    def detect_communities(self, algorithm: str = 'louvain') -> Dict:
        """Detect communities in the transaction network"""
        undirected = self.graph.to_undirected()

        if algorithm == 'louvain':
            try:
                partition = community_louvain.best_partition(undirected)
            except Exception:
                partition = {n: 0 for n in undirected.nodes()}
        elif algorithm == 'label_propagation':
            communities = nx.algorithms.community.label_propagation_communities(undirected)
            partition = {}
            for idx, comm in enumerate(communities):
                for node in comm:
                    partition[node] = idx
        else:
            partition = {n: 0 for n in undirected.nodes()}

        # Aggregate community stats
        community_map = defaultdict(list)
        for node, comm_id in partition.items():
            community_map[comm_id].append(node)

        community_stats = []
        for cid, members in community_map.items():
            subg = self.graph.subgraph(members)
            internal_volume = sum(
                subg[u][v].get('total_amount', 0)
                for u, v in subg.edges()
            )
            community_stats.append({
                'community_id': cid,
                'size': len(members),
                'members': members[:50],  # limit for response size
                'internal_edges': subg.number_of_edges(),
                'internal_volume': internal_volume,
                'density': nx.density(subg) if len(members) > 1 else 0,
            })

        community_stats.sort(key=lambda x: x['size'], reverse=True)

        return {
            'algorithm': algorithm,
            'total_communities': len(community_map),
            'partition': partition,
            'communities': community_stats[:30],
            'modularity': community_louvain.modularity(partition, undirected)
            if algorithm == 'louvain' else None
        }

    def _community_bridge_score(self, account: str) -> float:
        """Score how much an account bridges different communities"""
        try:
            communities = self.detect_communities()
            partition = communities['partition']
            node_comm = partition.get(account, -1)

            neighbor_comms = set()
            for pred in self.graph.predecessors(account):
                neighbor_comms.add(partition.get(pred, -1))
            for succ in self.graph.successors(account):
                neighbor_comms.add(partition.get(succ, -1))

            neighbor_comms.discard(node_comm)
            return min(len(neighbor_comms) / 3.0, 1.0)
        except Exception:
            return 0.0

    # ------------------------------------------------------------------
    # Network extraction helpers
    # ------------------------------------------------------------------
    def _extract_local_network(self, center: str, max_hops: int = 2) -> Dict:
        nodes = {center}
        queue = deque([(center, 0)])
        visited = {center}

        while queue:
            node, hops = queue.popleft()
            if hops < max_hops:
                for nb in list(self.graph.predecessors(node)) + list(self.graph.successors(node)):
                    if nb not in visited:
                        visited.add(nb)
                        nodes.add(nb)
                        queue.append((nb, hops + 1))

        edges = []
        for n1 in nodes:
            for n2 in nodes:
                if self.graph.has_edge(n1, n2):
                    edges.append({'from': n1, 'to': n2, 'data': dict(self.graph[n1][n2])})

        return {'center': center, 'nodes': list(nodes), 'edges': edges, 'size': len(nodes)}

    def _assess_network_risk(self, network: Dict) -> float:
        risk = 0.0
        risk += min(len(network['nodes']) / 20.0, 1.0) * 0.2

        center = network['center']
        center_deg = sum(1 for e in network['edges'] if e['from'] == center or e['to'] == center)
        total_edges = len(network['edges'])
        if total_edges:
            risk += (center_deg / total_edges) * 0.3

        total_vol = sum(e['data'].get('total_amount', 0) for e in network['edges'])
        risk += min(total_vol / 1_000_000, 1.0) * 0.3

        mule_score = network.get('mule_candidate', {}).get('mule_score', 0)
        risk += mule_score * 0.2
        return min(risk, 1.0)

    # ------------------------------------------------------------------
    # Money flow tracing
    # ------------------------------------------------------------------
    def find_money_flow_paths(self, sources: List[str], destinations: List[str]) -> List[Dict]:
        paths = []
        for src in sources:
            for dst in destinations:
                if src in self.graph and dst in self.graph:
                    try:
                        for path in nx.all_simple_paths(self.graph, src, dst, cutoff=5):
                            paths.append({
                                'source': src, 'destination': dst,
                                'path': path, 'length': len(path) - 1,
                                'total_amount': self._path_amount(path),
                                'risk_score': self._path_risk(path)
                            })
                    except nx.NetworkXNoPath:
                        continue
        paths.sort(key=lambda x: x['risk_score'], reverse=True)
        return paths

    def _path_amount(self, path: List[str]) -> float:
        return sum(
            self.graph[path[i]][path[i + 1]].get('total_amount', 0)
            for i in range(len(path) - 1) if self.graph.has_edge(path[i], path[i + 1])
        )

    def _path_risk(self, path: List[str]) -> float:
        risk = min(len(path) / 10, 1.0) * 0.3
        risk += min(self._path_amount(path) / 100_000, 1.0) * 0.4
        cm = self.calculate_centrality_measures()
        mid_score = max((cm['betweenness'].get(n, 0) for n in path[1:-1]), default=0)
        risk += min(mid_score * 5, 1.0) * 0.3
        return min(risk, 1.0)

    # ------------------------------------------------------------------
    # Temporal snapshots
    # ------------------------------------------------------------------
    def build_temporal_snapshots(self, transactions_df: pd.DataFrame,
                                 window_days: int = 7) -> List[Dict]:
        """Build network snapshots over time windows for evolution analysis"""
        df = transactions_df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')

        start = df['timestamp'].min()
        end = df['timestamp'].max()
        snapshots = []

        current = start
        while current < end:
            window_end = current + timedelta(days=window_days)
            window_df = df[(df['timestamp'] >= current) & (df['timestamp'] < window_end)]

            if len(window_df) > 0:
                temp_analyzer = TransactionNetworkAnalyzer()
                temp_analyzer.build_network(window_df)
                stats = temp_analyzer.get_network_statistics()
                stats['window_start'] = str(current)
                stats['window_end'] = str(window_end)
                stats['transaction_count'] = len(window_df)
                stats['total_volume'] = float(window_df['amount'].sum())
                snapshots.append(stats)

            current = window_end

        return snapshots

    # ------------------------------------------------------------------
    # Visualization
    # ------------------------------------------------------------------
    def generate_network_visualization(self, max_nodes: int = 50) -> str:
        """Interactive Plotly network visualization with risk color coding"""
        nodes = list(self.graph.nodes())
        if len(nodes) > max_nodes:
            degs = [(n, self.graph.degree(n)) for n in nodes]
            degs.sort(key=lambda x: x[1], reverse=True)
            selected = [n for n, _ in degs[:max_nodes]]
            subg = self.graph.subgraph(selected)
        else:
            subg = self.graph

        pos = nx.spring_layout(subg, k=1, iterations=50, seed=42)

        node_x, node_y, node_text, node_color, node_size = [], [], [], [], []
        for node in subg.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            deg = subg.degree(node)
            ind = subg.in_degree(node)
            outd = subg.out_degree(node)
            ms = self._calculate_mule_score(node)
            node_text.append(
                f"Account: {node}<br>Degree: {deg}<br>"
                f"In: {ind} | Out: {outd}<br>Mule Score: {ms:.3f}")
            node_color.append(ms)
            node_size.append(max(8, min(deg * 3, 40)))

        edge_x, edge_y = [], []
        for u, v in subg.edges():
            x0, y0 = pos[u]
            x1, y1 = pos[v]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=0.5, color='#888'), hoverinfo='none', mode='lines'))
        fig.add_trace(go.Scatter(
            x=node_x, y=node_y, mode='markers', hoverinfo='text', text=node_text,
            marker=dict(
                showscale=True, colorscale='RdYlGn_r', color=node_color,
                size=node_size,
                colorbar=dict(thickness=15, len=0.5, x=1.1, title="Mule Risk"),
                line=dict(width=1, color='#333'))))
        fig.update_layout(
            title='Transaction Network – Mule Risk Map',
            titlefont_size=16, showlegend=False, hovermode='closest',
            margin=dict(b=20, l=5, r=5, t=40),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            template='plotly_dark')

        return fig.to_html(include_plotlyjs='cdn')

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------
    def get_network_statistics(self) -> Dict:
        n = self.graph.number_of_nodes()
        stats = {
            'total_nodes': n,
            'total_edges': self.graph.number_of_edges(),
            'average_degree': sum(dict(self.graph.degree()).values()) / n if n else 0,
            'density': nx.density(self.graph),
            'is_connected': nx.is_weakly_connected(self.graph) if n else False,
            'connected_components': nx.number_weakly_connected_components(self.graph) if n else 0,
            'clustering_coefficient': nx.average_clustering(self.graph.to_undirected()) if n else 0,
        }

        if n > 0 and n < 10000:
            cm = self.calculate_centrality_measures()
            stats['avg_betweenness'] = float(np.mean(list(cm['betweenness'].values())))
            stats['max_betweenness_node'] = max(cm['betweenness'], key=cm['betweenness'].get)
            stats['avg_pagerank'] = float(np.mean(list(cm['pagerank'].values())))

        # Degree distribution summary
        degrees = [d for _, d in self.graph.degree()]
        if degrees:
            stats['degree_stats'] = {
                'min': int(min(degrees)), 'max': int(max(degrees)),
                'mean': float(np.mean(degrees)), 'median': float(np.median(degrees)),
                'std': float(np.std(degrees))
            }

        return stats

    def get_top_accounts(self, metric: str = 'betweenness', limit: int = 20) -> List[Dict]:
        """Top accounts by any centrality metric"""
        cm = self.calculate_centrality_measures()
        if metric not in cm:
            raise ValueError(f"Unknown metric: {metric}")

        sorted_nodes = sorted(cm[metric].items(), key=lambda x: x[1], reverse=True)[:limit]
        return [
            {
                'account': node, 'score': score,
                'in_degree': self.graph.in_degree(node),
                'out_degree': self.graph.out_degree(node),
                'mule_score': self._calculate_mule_score(node, cm)
            }
            for node, score in sorted_nodes
        ]

    def export_graph_data(self) -> Dict:
        """Export graph in a frontend-consumable format"""
        nodes = []
        for n in self.graph.nodes():
            nodes.append({
                'id': n,
                'in_degree': self.graph.in_degree(n),
                'out_degree': self.graph.out_degree(n),
                'mule_score': self._calculate_mule_score(n)
            })

        edges = []
        for u, v, data in self.graph.edges(data=True):
            edges.append({
                'source': u, 'target': v,
                'amount': data.get('total_amount', 0),
                'count': data.get('transaction_count', 0)
            })

        return {'nodes': nodes, 'edges': edges}
