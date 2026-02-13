import pandas as pd
from backend.processing_engine import GridMappingEngine
import sys
import os
sys.path.append(os.getcwd())
import backend.processing_engine
GridMappingEngine = backend.processing_engine.GridMappingEngine

def run_cli_mapping():
    file_path = 'sample_grid_data.xlsx'
    if not os.path.exists(file_path):
        print(f"Error: {file_path} not found. Generate it first.")
        return

    print(f"--- Processing {file_path} ---")
    excel_data = pd.read_excel(file_path, sheet_name=None)
    
    if 'Meters' not in excel_data:
        print("Error: Sheet 'Meters' missing.")
        return
        
    meter_df = excel_data['Meters']
    tx_df = excel_data.get('Transformers', None)
    
    engine = GridMappingEngine()
    results = engine.process_mapping(meter_df, tx_df)
    
    print("\n--- Mapping Results (Meters to Transformers) ---")
    print(results.to_string(index=False))
    
    # Save results
    results.to_excel('mapping_results_output.xlsx', index=False)
    print("\nResults saved to: mapping_results_output.xlsx")

if __name__ == "__main__":
    run_cli_mapping()
