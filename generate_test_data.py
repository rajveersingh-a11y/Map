import pandas as pd
import numpy as np

# Set seed for reproducibility
np.random.seed(42)

# Grid Configuration
num_transformers = 50
meters_per_tx = 6 # Total 300 meters
hours = 48
timestamps = pd.date_range("2023-01-01", periods=hours, freq="h")

# 1. Create Transformers (DTRs) with 3-Phase Voltage profiles
tx_records = []
for i in range(num_transformers):
    tx_id = f'DTR_{chr(65+i)}'
    lat = 12.9716 + np.random.uniform(-0.02, 0.02)
    lon = 77.5946 + np.random.uniform(-0.02, 0.02)
    
    # Base voltage pattern for the local area
    base_v = 232 + 4 * np.sin(np.linspace(0, 4 * np.pi, hours))
    
    # Each phase has slightly different load/noise
    v_a = base_v + np.random.normal(0, 0.2, hours)
    v_b = base_v - 1.5 + np.random.normal(0, 0.2, hours) # Phase B slightly lower
    v_c = base_v + 1.0 + np.random.normal(0, 0.2, hours) # Phase C slightly higher

    for t_idx, t in enumerate(timestamps):
        tx_records.append({
            'TransformerID': tx_id,
            'Timestamp': t,
            'Voltage_A': float(round(v_a[t_idx], 2)),
            'Voltage_B': float(round(v_b[t_idx], 2)),
            'Voltage_C': float(round(v_c[t_idx], 2)),
            'Latitude': lat,
            'Longitude': lon
        })

tx_df = pd.DataFrame(tx_records)

# 2. Create Meters Data
meter_records = []
ground_truth = []
phases = ['A', 'B', 'C']

for i in range(num_transformers):
    tx_id = f'DTR_{chr(65+i)}'
    tx_profile = tx_df[tx_df['TransformerID'] == tx_id].set_index('Timestamp')
    
    for m_idx in range(meters_per_tx):
        meter_id = f'MTR_{tx_id[-1]}_{m_idx+1:02d}'
        assigned_phase = np.random.choice(phases)
        
        # Save Ground Truth for validation script
        ground_truth.append({
            'MeterID': meter_id,
            'ActualTransformerID': tx_id,
            'ActualPhase': assigned_phase
        })

        # Meter location near its transformer
        lat = tx_profile['Latitude'].iloc[0] + np.random.normal(0, 0.001)
        lon = tx_profile['Longitude'].iloc[0] + np.random.normal(0, 0.001)
        
        # Get the source voltage from the assigned phase
        source_v_col = f'Voltage_{assigned_phase}'
        source_v = tx_profile[source_v_col].values
        
        # Add voltage drop (line loss) and meter-level noise
        v_drop = np.random.uniform(0.2, 1.5)
        meter_v = source_v - v_drop + np.random.normal(0, 0.3, hours)
        
        for t_idx, t in enumerate(timestamps):
            meter_records.append({
                'MeterID': meter_id,
                'Timestamp': t,
                'Voltage': float(round(meter_v[t_idx], 2)),
                'lat': lat,
                'long': lon
            })

meter_df = pd.DataFrame(meter_records)
gt_df = pd.DataFrame(ground_truth)

# 3. Save to Excel
output_file = 'sample_grid_data_3phase.xlsx'
with pd.ExcelWriter(output_file) as writer:
    meter_df.to_excel(writer, sheet_name='Meters', index=False)
    # We provide static TX data plus profiles
    tx_static = tx_df.drop_duplicates('TransformerID')[['TransformerID', 'Latitude', 'Longitude']]
    tx_static.to_excel(writer, sheet_name='Transformers', index=False)
    tx_df.to_excel(writer, sheet_name='Transformer_Voltages', index=False)
    gt_df.to_excel(writer, sheet_name='GroundTruth', index=False)

print(f"3-Phase dataset generated: {output_file}")
