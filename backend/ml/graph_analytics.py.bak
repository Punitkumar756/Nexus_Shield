import networkx as nx
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Set
from collections import defaultdict, deque
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

class TransactionNetworkAnalyzer:
    """
    Graph Analytics for Money Flow Analysis
    
    Analyzes transaction networks to:
    1. Identify money mule networks
    2. Detect suspicious money flow patterns
    3. Calculate network centrality measures
    4. Find shortest paths between accounts
    """
    
    def __init__(self):
        self.graph = nx.DiGraph()  # Directed graph for money flow
        self.account_metadata = {}
        self.transaction_metadata = {}
        
    def build_network(self, transactions_df: pd.DataFrame, accounts_df: pd.DataFrame = None):
        """Build the transaction network graph"""
        
        self.graph.clear()
        
        # Add accounts as nodes
        if accounts_df is not None:
            for _, account in accounts_df.iterrows():
                self.graph.add_node(
                    account['account_number'],
                    **account.to_dict()
                )
                self.account_metadata[account['account_number']] = account.to_dict()
        
        # Add transactions as edges
        for _, transaction in transactions_df.iterrows():
            from_account = transaction['from_account_number']
            to_account = transaction['to_account_number']
            
            # Add nodes if they don't exist
            if from_account not in self.graph:
                self.graph.add_node(from_account)
            if to_account not in self.graph:
                self.graph.add_node(to_account)
            
            # Add edge with transaction data
            edge_data = transaction.to_dict()
            
            if self.graph.has_edge(from_account, to_account):
                # Update existing edge (aggregate transactions)
                existing_data = self.graph[from_account][to_account]
                existing_data['total_amount'] = existing_data.get('total_amount', 0) + transaction['amount']
                existing_data['transaction_count'] = existing_data.get('transaction_count', 0) + 1
                existing_data['transactions'].append(edge_data)
            else:
                # Create new edge
                self.graph.add_edge(
                    from_account, 
                    to_account,
                    total_amount=transaction['amount'],
                    transaction_count=1,
                    transactions=[edge_data],
                    **edge_data
                )
    
    def detect_mule_networks(self, min_network_size: int = 3) -> List[Dict]:
        """
        Detect potential money mule networks
        
        Characteristics of mule networks:
        1. Hub-and-spoke topology (one central account receiving from many)
        2. Quick turnaround (money flows through rapidly)
        3. Layered structure (multiple hops to destination)
        4. High betweenness centrality for mule accounts
        """
        
        suspected_networks = []
        
        # Calculate centrality measures
        centrality_measures = self.calculate_centrality_measures()
        
        # Find potential hub accounts (high in-degree, high betweenness)
        potential_mules = []
        
        for node in self.graph.nodes():
            in_degree = self.graph.in_degree(node)
            out_degree = self.graph.out_degree(node)
            betweenness = centrality_measures['betweenness'].get(node, 0)
            
            # Mule characteristics: high in-degree, moderate out-degree, high betweenness
            if in_degree >= 3 and out_degree >= 1 and betweenness > 0.1:
                potential_mules.append({
                    'account': node,
                    'in_degree': in_degree,
                    'out_degree': out_degree,
                    'betweenness': betweenness,
                    'mule_score': self._calculate_mule_score(node)
                })
        
        # Sort by mule score
        potential_mules.sort(key=lambda x: x['mule_score'], reverse=True)
        
        # Build network clusters around potential mules
        for mule in potential_mules[:10]:  # Top 10 candidates
            network = self._extract_local_network(mule['account'], max_hops=2)
            
            if len(network['nodes']) >= min_network_size:
                network['mule_candidate'] = mule
                network['risk_score'] = self._assess_network_risk(network)
                suspected_networks.append(network)
        
        return suspected_networks
    
    def _calculate_mule_score(self, account: str) -> float:
        """Calculate a composite mule suspicion score for an account"""
        
        score = 0.0
        
        # In-degree score (more sources = higher score)
        in_degree = self.graph.in_degree(account)
        score += min(in_degree / 10.0, 1.0) * 0.3  # Max 0.3
        
        # Out-degree score (few destinations = higher score for mules)
        out_degree = self.graph.out_degree(account)
        if out_degree > 0:
            score += min(2.0 / out_degree, 1.0) * 0.2  # Max 0.2
        
        # Volume concentration (large amounts through few transactions)
        if account in self.graph:
            incoming_edges = list(self.graph.predecessors(account))
            total_volume = sum(
                self.graph[pred][account].get('total_amount', 0) 
                for pred in incoming_edges
            )
            total_transactions = sum(
                self.graph[pred][account].get('transaction_count', 0)
                for pred in incoming_edges
            )
            
            if total_transactions > 0:
                avg_transaction = total_volume / total_transactions
                # Higher average transaction amount = higher score
                score += min(avg_transaction / 10000.0, 1.0) * 0.2  # Max 0.2
        
        # Time-based velocity (quick turnaround)
        velocity_score = self._calculate_velocity_score(account)
        score += velocity_score * 0.3  # Max 0.3
        
        return score
    
    def _calculate_velocity_score(self, account: str) -> float:
        """Calculate velocity score based on transaction timing"""
        
        # Get all transactions involving this account
        incoming_times = []
        outgoing_times = []
        
        # Incoming transactions
        for pred in self.graph.predecessors(account):
            edge_data = self.graph[pred][account]
            for transaction in edge_data.get('transactions', []):
                incoming_times.append(pd.to_datetime(transaction['timestamp']))
        
        # Outgoing transactions
        for succ in self.graph.successors(account):
            edge_data = self.graph[account][succ]
            for transaction in edge_data.get('transactions', []):
                outgoing_times.append(pd.to_datetime(transaction['timestamp']))
        
        if not incoming_times or not outgoing_times:
            return 0.0
        
        # Calculate average time between incoming and outgoing transactions
        turnaround_times = []
        for out_time in outgoing_times:
            closest_in_time = min(incoming_times, key=lambda x: abs((x - out_time).total_seconds()))
            turnaround_hours = abs((out_time - closest_in_time).total_seconds()) / 3600
            turnaround_times.append(turnaround_hours)
        
        avg_turnaround = np.mean(turnaround_times)
        
        # Shorter turnaround = higher velocity score
        if avg_turnaround < 1:  # Less than 1 hour
            return 1.0
        elif avg_turnaround < 24:  # Less than 1 day
            return 0.7
        elif avg_turnaround < 168:  # Less than 1 week
            return 0.4
        else:
            return 0.1
    
    def _extract_local_network(self, center_account: str, max_hops: int = 2) -> Dict:
        """Extract local network around a center account"""
        
        nodes = set([center_account])
        edges = []
        
        # BFS to find nodes within max_hops
        queue = deque([(center_account, 0)])
        visited = set([center_account])
        
        while queue:
            node, hops = queue.popleft()
            
            if hops < max_hops:
                # Add predecessors and successors
                for neighbor in list(self.graph.predecessors(node)) + list(self.graph.successors(node)):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        nodes.add(neighbor)
                        queue.append((neighbor, hops + 1))
        
        # Extract edges within the local network
        for node1 in nodes:
            for node2 in nodes:
                if self.graph.has_edge(node1, node2):
                    edge_data = self.graph[node1][node2]
                    edges.append({
                        'from': node1,
                        'to': node2,
                        'data': edge_data
                    })
        
        return {
            'center': center_account,
            'nodes': list(nodes),
            'edges': edges,
            'size': len(nodes)
        }
    
    def _assess_network_risk(self, network: Dict) -> float:
        """Assess the risk level of a network"""
        
        risk_score = 0.0
        
        # Size factor
        size_score = min(len(network['nodes']) / 20.0, 1.0) * 0.2
        risk_score += size_score
        
        # Centralization factor (hub-and-spoke structure)
        center = network['center']
        center_degree = sum(1 for edge in network['edges'] if edge['from'] == center or edge['to'] == center)
        total_edges = len(network['edges'])
        
        if total_edges > 0:
            centralization_score = center_degree / total_edges * 0.3
            risk_score += centralization_score
        
        # Volume factor
        total_volume = sum(edge['data'].get('total_amount', 0) for edge in network['edges'])
        volume_score = min(total_volume / 1000000.0, 1.0) * 0.3  # Max at $1M
        risk_score += volume_score
        
        # Velocity factor (from mule candidate)
        mule_score = network.get('mule_candidate', {}).get('mule_score', 0)
        risk_score += mule_score * 0.2
        
        return risk_score
    
    def calculate_centrality_measures(self) -> Dict:
        """Calculate various centrality measures for all nodes"""
        
        measures = {}
        
        try:
            measures['betweenness'] = nx.betweenness_centrality(self.graph)
            measures['closeness'] = nx.closeness_centrality(self.graph)
            measures['eigenvector'] = nx.eigenvector_centrality(self.graph, max_iter=1000)
            measures['pagerank'] = nx.pagerank(self.graph)
        except:
            # Handle convergence issues
            measures['betweenness'] = {node: 0 for node in self.graph.nodes()}
            measures['closeness'] = {node: 0 for node in self.graph.nodes()}
            measures['eigenvector'] = {node: 0 for node in self.graph.nodes()}
            measures['pagerank'] = {node: 0 for node in self.graph.nodes()}
        
        return measures
    
    def find_money_flow_paths(self, source_accounts: List[str], destination_accounts: List[str]) -> List[Dict]:
        """Find all paths between source and destination accounts"""
        
        paths = []
        
        for source in source_accounts:
            for destination in destination_accounts:
                if source in self.graph and destination in self.graph:
                    try:
                        # Find all simple paths (no cycles)
                        all_paths = list(nx.all_simple_paths(self.graph, source, destination, cutoff=5))
                        
                        for path in all_paths:
                            path_info = {
                                'source': source,
                                'destination': destination,
                                'path': path,
                                'length': len(path) - 1,
                                'total_amount': self._calculate_path_amount(path),
                                'risk_score': self._calculate_path_risk(path)
                            }
                            paths.append(path_info)
                    
                    except nx.NetworkXNoPath:
                        continue
        
        # Sort by risk score
        paths.sort(key=lambda x: x['risk_score'], reverse=True)
        
        return paths
    
    def _calculate_path_amount(self, path: List[str]) -> float:
        """Calculate total amount flowing through a path"""
        
        total_amount = 0.0
        
        for i in range(len(path) - 1):
            from_node = path[i]
            to_node = path[i + 1]
            
            if self.graph.has_edge(from_node, to_node):
                edge_data = self.graph[from_node][to_node]
                total_amount += edge_data.get('total_amount', 0)
        
        return total_amount
    
    def _calculate_path_risk(self, path: List[str]) -> float:
        """Calculate risk score for a money flow path"""
        
        risk_score = 0.0
        
        # Length factor (longer paths = higher risk)
        length_score = min(len(path) / 10.0, 1.0) * 0.3
        risk_score += length_score
        
        # Amount factor
        total_amount = self._calculate_path_amount(path)
        amount_score = min(total_amount / 100000.0, 1.0) * 0.4  # Max at $100K
        risk_score += amount_score
        
        # Intermediate nodes factor (potential mules)
        intermediate_score = 0.0
        for node in path[1:-1]:  # Exclude source and destination
            node_score = self._calculate_mule_score(node)
            intermediate_score = max(intermediate_score, node_score)
        
        risk_score += intermediate_score * 0.3
        
        return risk_score
    
    def generate_network_visualization(self, max_nodes: int = 50) -> str:
        """Generate interactive network visualization using Plotly"""
        
        # Sample nodes if too many
        nodes = list(self.graph.nodes())
        if len(nodes) > max_nodes:
            # Select most connected nodes
            node_degrees = [(node, self.graph.degree(node)) for node in nodes]
            node_degrees.sort(key=lambda x: x[1], reverse=True)
            selected_nodes = [node for node, _ in node_degrees[:max_nodes]]
            subgraph = self.graph.subgraph(selected_nodes)
        else:
            subgraph = self.graph
        
        # Create layout
        pos = nx.spring_layout(subgraph, k=1, iterations=50)
        
        # Prepare node trace
        node_x = []
        node_y = []
        node_text = []
        node_color = []
        
        for node in subgraph.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            
            # Node info
            degree = subgraph.degree(node)
            in_degree = subgraph.in_degree(node)
            out_degree = subgraph.out_degree(node)
            
            node_text.append(f"Account: {node}<br>Degree: {degree}<br>In: {in_degree}<br>Out: {out_degree}")
            
            # Color by mule score
            mule_score = self._calculate_mule_score(node)
            node_color.append(mule_score)
        
        # Prepare edge trace
        edge_x = []
        edge_y = []
        
        for edge in subgraph.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
        
        # Create figure
        fig = go.Figure()
        
        # Add edges
        fig.add_trace(go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=0.5, color='#888'),
            hoverinfo='none',
            mode='lines'
        ))
        
        # Add nodes
        fig.add_trace(go.Scatter(
            x=node_x, y=node_y,
            mode='markers',
            hoverinfo='text',
            text=node_text,
            marker=dict(
                showscale=True,
                colorscale='Reds',
                reversescale=True,
                color=node_color,
                size=10,
                colorbar=dict(
                    thickness=15,
                    len=0.5,
                    x=1.1,
                    title="Mule Risk Score"
                ),
                line=dict(width=2)
            )
        ))
        
        fig.update_layout(
            title='Transaction Network - Mule Detection',
            titlefont_size=16,
            showlegend=False,
            hovermode='closest',
            margin=dict(b=20,l=5,r=5,t=40),
            annotations=[ dict(
                text="Red nodes indicate higher mule risk",
                showarrow=False,
                xref="paper", yref="paper",
                x=0.005, y=-0.002,
                xanchor='left', yanchor='bottom',
                font=dict(color="black", size=12)
            )],
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False)
        )
        
        return fig.to_html()
    
    def get_network_statistics(self) -> Dict:
        """Get comprehensive network statistics"""
        
        stats = {
            'total_nodes': self.graph.number_of_nodes(),
            'total_edges': self.graph.number_of_edges(),
            'average_degree': sum(dict(self.graph.degree()).values()) / self.graph.number_of_nodes() if self.graph.number_of_nodes() > 0 else 0,
            'density': nx.density(self.graph),
            'is_connected': nx.is_weakly_connected(self.graph),
            'connected_components': nx.number_weakly_connected_components(self.graph),
            'clustering_coefficient': nx.average_clustering(self.graph.to_undirected()) if self.graph.number_of_nodes() > 0 else 0
        }
        
        return stats