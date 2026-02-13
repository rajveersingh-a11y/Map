import pandas as pd
import numpy as np
from scipy.spatial.distance import cdist
from datetime import datetime

class GridMappingEngine:
    def __init__(self, voltage_threshold=0.9, distance_threshold_km=0.5):
        self.voltage_threshold = voltage_threshold
        self.distance_threshold_km = distance_threshold_km

    def calculate_voltage_correlation(self, meter_voltages):
        """
        meter_voltages: DataFrame with meters as columns and timestamps as rows.
        Returns a correlation matrix.
        """
        return meter_voltages.corr()

    def haversine_distance(self, lat1, lon1, lat2, lon2):
        """Standard haversine distance with robust casting."""
        try:
            # Explicitly cast to float to prevent numpy casting errors
            lat1, lon1, lat2, lon2 = map(float, [lat1, lon1, lat2, lon2])
            lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])

            dlon = lon2 - lon1 
            dlat = lat2 - lat1 
            a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
            c = 2 * np.arcsin(np.sqrt(a)) 
            r = 6371 
            return float(c * r)
        except Exception as e:
            print(f"Distance calculation error: {e} with inputs: {lat1}, {lon1}, {lat2}, {lon2}")
            return 999.9

    def normalize_columns(self, df):
        """Standardize column names for Latitude/Longitude/MeterID."""
        col_map = {
            'meterid': 'MeterID',
            'meter_id': 'MeterID',
            'id': 'MeterID',
            'latitude': 'Latitude',
            'lat': 'Latitude',
            'longitude': 'Longitude',
            'long': 'Longitude',
            'lon': 'Longitude',
            'transformerid': 'TransformerID',
            'transformer_id': 'TransformerID',
            'tx_id': 'TransformerID',
            'txid': 'TransformerID',
            'voltage': 'Voltage',
            'v': 'Voltage',
            'timestamp': 'Timestamp',
            'time': 'Timestamp'
        }
        # Normalize existing columns to lowercase for easy lookup
        current_cols = {c.lower(): c for c in df.columns}
        rename_map = {}
        for key, standard in col_map.items():
            if key in current_cols:
                rename_map[current_cols[key]] = standard
        
        return df.rename(columns=rename_map)

    def process_mapping(self, meter_data, transformer_data=None, tx_profiles=None):
        """
        meter_data: DataFrame with columns for ID, Time, Voltage, Lat, Lon
        transformer_data: DataFrame with columns for ID, Lat, Lon
        tx_profiles: DataFrame with [TransformerID, Timestamp, Voltage_A, Voltage_B, Voltage_C]
        """
        # Standardize columns
        meter_data = self.normalize_columns(meter_data)
        if transformer_data is not None:
            transformer_data = self.normalize_columns(transformer_data)

        # Basic Check
        required_meter = ['MeterID', 'Timestamp', 'Voltage', 'Latitude', 'Longitude']
        for col in required_meter:
            if col not in meter_data.columns:
                raise ValueError(f"Meter data missing required column: {col}. Found: {list(meter_data.columns)}")

        # Drop duplicates to prevent pivot failure
        meter_data = meter_data.drop_duplicates(subset=['Timestamp', 'MeterID'])
        
        # Pivot meter data to get voltage profiles
        voltage_profiles = meter_data.pivot(index='Timestamp', columns='MeterID', values='Voltage')
        
        # Fill missing values if any
        voltage_profiles = voltage_profiles.ffill().bfill()
        
        # Calculate correlation matrix (Meter-to-Meter)
        corr_matrix = voltage_profiles.corr()
        
        # Get meter locations
        meter_locs = meter_data[['MeterID', 'Latitude', 'Longitude']].drop_duplicates().set_index('MeterID')
        meter_locs['Latitude'] = meter_locs['Latitude'].astype(float)
        meter_locs['Longitude'] = meter_locs['Longitude'].astype(float)
        
        results = []
        
        if transformer_data is not None:
            transformer_data['Latitude'] = transformer_data['Latitude'].astype(float)
            transformer_data['Longitude'] = transformer_data['Longitude'].astype(float)
            
            required_tx = ['TransformerID', 'Latitude', 'Longitude']
            for col in required_tx:
                if col not in transformer_data.columns:
                    raise ValueError(f"Transformer data missing required column: {col}")

            # Mapping using geospatial proximity
            for meter_id in meter_locs.index:
                m_lat, m_lon = meter_locs.loc[meter_id]
                m_profile = voltage_profiles[meter_id]
                
                # Calculate distances to all transformers
                distances = transformer_data.apply(
                    lambda row: self.haversine_distance(m_lat, m_lon, row['Latitude'], row['Longitude']), 
                    axis=1
                )
                
                nearest_tx_idx = distances.idxmin()
                best_tx = transformer_data.loc[nearest_tx_idx]
                tx_id = best_tx['TransformerID']
                
                # HYBRID MAPPING INTELLIGENCE
                assigned_phase = "Unknown"
                phase_conf = 0.0
                hybrid_score = 0.0
                
                if tx_profiles is not None and tx_id in tx_profiles['TransformerID'].values:
                    # Get this transformer's 3-phase profiles
                    tx_p = tx_profiles[tx_profiles['TransformerID'] == tx_id].set_index('Timestamp')
                    tx_p = tx_p[['Voltage_A', 'Voltage_B', 'Voltage_C']].ffill().bfill()
                    
                    # Align with meter timestamps
                    common_idx = m_profile.index.intersection(tx_p.index)
                    if not common_idx.empty:
                        m_aligned = m_profile.loc[common_idx]
                        tx_aligned = tx_p.loc[common_idx]
                        
                        # Phase Correlation Analysis
                        phase_corrs = {
                            'A': m_aligned.corr(tx_aligned['Voltage_A']),
                            'B': m_aligned.corr(tx_aligned['Voltage_B']),
                            'C': m_aligned.corr(tx_aligned['Voltage_C'])
                        }
                        assigned_phase = max(phase_corrs, key=phase_corrs.get)
                        phase_conf = phase_corrs[assigned_phase]
                        
                        # Hybrid Logic: Weight the match
                        # We penalize distance and reward correlation
                        dist_penalty = (distances.min() / self.distance_threshold_km) * 0.2
                        hybrid_score = phase_conf - dist_penalty

                results.append({
                    'MeterID': meter_id,
                    'MappedTransformerID': tx_id,
                    'Distance_km': distances.min(),
                    'Correlation': round(float(phase_conf), 4) if phase_conf > 0 else 0.0,
                    'HybridScore': round(float(hybrid_score), 4),
                    'Phase': assigned_phase,
                    'Status': 'Healthy' if hybrid_score > 0.85 else 'Review Required',
                    'Lat': m_lat,
                    'Lon': m_lon,
                    'VoltageProfile': m_profile.tail(10).tolist()
                })
            
            grid_layout = {
                'transformers': transformer_data.to_dict(orient='records'),
                'meters': results
            }
        else:
            grid_layout = {'transformers': [], 'meters': []}
            
        return {
            'mapping': results,
            'grid_layout': grid_layout,
            'correlation_matrix': corr_matrix.round(2).to_dict()
        }

# Example usage for testing
if __name__ == "__main__":
    # Create dummy data
    timestamps = pd.date_range("2023-01-01", periods=24, freq="H")
    meters = ['M1', 'M2', 'M3']
    
    data = []
    for m in meters:
        base_v = 230 + np.random.normal(0, 1)
        for t in timestamps:
            data.append({
                'MeterID': m,
                'Timestamp': t,
                'Voltage': base_v + np.random.normal(0, 0.5),
                'Latitude': 12.9716 + np.random.normal(0, 0.001),
                'Longitude': 77.5946 + np.random.normal(0, 0.001)
            })
    
    meter_df = pd.DataFrame(data)
    
    tx_data = pd.DataFrame([
        {'TransformerID': 'TX1', 'Latitude': 12.9716, 'Longitude': 77.5946},
        {'TransformerID': 'TX2', 'Latitude': 12.9816, 'Longitude': 77.6046}
    ])
    
    engine = GridMappingEngine()
    mapping = engine.process_mapping(meter_df, tx_data)
    print(mapping)
