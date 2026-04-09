"""
route_optimizer.py
Finds alternative flight routes avoiding disrupted airports using Graph Theory
"""

import pandas as pd
import networkx as nx

class RouteOptimizer:
    """Finds optimal flight paths avoiding disruptions"""
    
    def __init__(self, routes_path='data/processed/routes_clean.csv', airports_path='data/processed/airports_clean.csv'):
        # Load Data
        try:
            self.routes_df = pd.read_csv(routes_path)
            self.airports_df = pd.read_csv(airports_path)
            
            # Clean column names
            self.routes_df.columns = self.routes_df.columns.str.strip()
            self.G = None
            self._build_graph()
            
        except FileNotFoundError:
            print("Warning: Route data not found. Optimizer inactive.")
        except Exception as e:
            print(f"Error initializing RouteOptimizer: {e}")

    def _build_graph(self):
        """Constructs Directed Graph network"""
        self.G = nx.DiGraph()
        
        # Add Nodes (Airports)
        for _, row in self.airports_df.iterrows():
            code = str(row['IATA']).strip()
            if len(code) == 3:
                self.G.add_node(code, lat=row.get('Latitude', 0), lon=row.get('Longitude', 0))
        
        # Add Edges (Routes)
        # Check column names (some datasets have 'source airport', others 'Source')
        src_col = 'source airport' if 'source airport' in self.routes_df.columns else 'Source'
        dst_col = 'destination apirport' if 'destination apirport' in self.routes_df.columns else 'Dest' # Note typo in some datasets
        if dst_col not in self.routes_df.columns and 'Dest' in self.routes_df.columns:
             dst_col = 'Dest'
        
        # Filter valid routes
        try:
            valid_routes = self.routes_df.dropna(subset=[src_col, dst_col])
            counts = valid_routes.groupby([src_col, dst_col]).size().reset_index(name='freq')
            
            for _, row in counts.iterrows():
                src, dst = str(row[src_col]).strip(), str(row[dst_col]).strip()
                if self.G.has_node(src) and self.G.has_node(dst):
                    # Weight = 1/freq (Higher frequency = Lower cost/better route)
                    weight = 1.0 / (row['freq'] + 1)
                    self.G.add_edge(src, dst, weight=weight)
        except KeyError as e:
            print(f"Column error building graph: {e}")
                
    def find_routes(self, source, dest, avoid_airports=None):
        """Finds k-shortest paths avoiding disrupted airports"""
        if not self.G or not self.G.has_node(source) or not self.G.has_node(dest):
            return []
            
        # Create a view of the graph removing avoided airports
        H = self.G.copy()
        if avoid_airports:
            for bad_airport in avoid_airports:
                if bad_airport in H and bad_airport not in [source, dest]:
                    H.remove_node(bad_airport)
        
        try:
            # Find 3 best paths efficiently (using generator)
            paths_gen = nx.shortest_simple_paths(H, source, dest, weight='weight')
            
            paths = []
            for i, p in enumerate(paths_gen):
                paths.append(p)
                if i >= 2: # Get top 3 (0, 1, 2)
                    break
            
            results = []
            for p in paths:
                stops = len(p) - 1
                if stops == 1: 
                    mode = "Direct Flight"
                else: 
                    mode = f"Flight via {', '.join(p[1:-1])}"
                
                results.append({
                    'steps': p,
                    'stops': stops,
                    'mode': mode,
                    'reliability': 'High' if stops <= 1 else 'Medium'
                })
            return results
        except nx.NetworkXNoPath:
            return []
        except Exception as e:
            print(f"Routing error: {e}")
            return []
    
    def find_alternative_routes(self, origin, destination, exclude_airports=None, k=3):
        """Find k alternative routes avoiding excluded airports"""
        if not self.G or origin not in self.G or destination not in self.G:
            return []
        
        exclude_airports = exclude_airports or []
        results = self.find_routes(origin, destination, avoid_airports=exclude_airports)
        
        return [{'path': r['steps'], 'weight': r['stops']} for r in results[:k]]
    
    def simulate_cascade(self, hub, severity=0.5, decay_rate=0.3, steps=2):
        """Simulate cascade effect from a disrupted hub across the network"""
        if not self.G or hub not in self.G:
            return {
                'total_airports': 0,
                'total_delay_minutes': 0,
                'estimated_passengers': 0,
                'impacted_airports': []
            }
        
        # Simple cascade simulation: spread from hub through k-hops
        impacted = {}
        visited = set([hub])
        queue = [(hub, 1.0, 0)]  # (airport, impact_factor, hops)
        
        while queue and queue[0][2] < steps:
            current, impact, hop = queue.pop(0)
            
            # Get neighbors
            neighbors = list(self.G.successors(current)) + list(self.G.predecessors(current))
            for neighbor in neighbors:
                if neighbor not in visited:
                    visited.add(neighbor)
                    # Reduce impact with each hop
                    new_impact = impact * (1 - decay_rate)
                    if new_impact > 0.1:  # Only track if impact > 10%
                        queue.append((neighbor, new_impact, hop + 1))
                        # Estimate delay: base 30 min * severity * impact factor
                        delay_mins = int(30 * severity * new_impact)
                        impacted[neighbor] = delay_mins
        
        # Convert to sorted list for display
        impacted_list = sorted(impacted.items(), key=lambda x: x[1], reverse=True)
        total_delay = sum(v for _, v in impacted_list)
        total_passengers = len(impacted_list) * 150  # Rough estimate: 150 passengers per affected airport
        
        return {
            'total_airports': len(impacted_list),
            'total_delay_minutes': total_delay,
            'estimated_passengers': total_passengers,
            'impacted_airports': impacted_list
        }
    
    def get_centrality_rankings(self):
        """Get hub criticality ranking by degree centrality"""
        if not self.G or len(self.G.nodes()) == 0:
            return []
        
        try:
            centrality = nx.degree_centrality(self.G)
            ranked = sorted(centrality.items(), key=lambda x: x[1], reverse=True)
            return ranked
        except Exception as e:
            print(f"Centrality calculation error: {e}")
            return []

if __name__ == "__main__":
    # Test
    try:
        # Use relative path for testing script execution from root
        ro = RouteOptimizer(routes_path='data/processed/routes_clean.csv', airports_path='data/processed/airports_clean.csv')
        print("Optimization Test:") 
        print("JFK -> LAS (Avoid ORD):")
        routes = ro.find_routes('JFK', 'LAS', avoid_airports=['ORD'])
        for r in routes:
            print(f"- {r['mode']} ({r['stops']} stops)")
    except Exception as e:
        print(f"Test Failed: {e}")

