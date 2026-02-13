import pandas as pd
import numpy as np
import sys
import os

# Add backend to path for importing engine
sys.path.append(os.path.join(os.getcwd(), 'backend'))
from processing_engine import GridMappingEngine

def run_validation(data_path):
    print(f"--- Smart Grid AI Validation Report ---")
    print(f"Loading Dataset: {data_path}\n")
    
    # 1. Load Data
    excel_data = pd.read_excel(data_path, sheet_name=None)
    meter_df = excel_data['Meters']
    tx_df = excel_data['Transformers']
    tx_profiles = excel_data.get('Transformer_Voltages', None)
    gt_df = excel_data.get('GroundTruth', None)
    
    if gt_df is None:
        print("Error: No GroundTruth sheet found in Excel. Run generate_test_data.py first.")
        return

    # 2. Run Engine
    engine = GridMappingEngine()
    print("AI Engine processing...")
    results = engine.process_mapping(meter_df, tx_df, tx_profiles)
    predictions = pd.DataFrame(results['mapping'])
    
    # 3. Merge for Comparison
    comparison = pd.merge(
        predictions, 
        gt_df, 
        on='MeterID'
    )
    
    # 4. Calculate Accuracy
    total = len(comparison)
    dtr_correct = (comparison['MappedTransformerID'] == comparison['ActualTransformerID']).sum()
    phase_correct = (comparison['Phase'] == comparison['ActualPhase']).sum()
    
    dtr_acc = (dtr_correct / total) * 100
    phase_acc = (phase_correct / total) * 100
    
    # 5. Output Metrics
    print(f"\nRESULTS SUMMARY")
    print(f"Total Meters Tested: {total}")
    print(f"DTR Mapping Accuracy: {dtr_acc:.2f}% ({dtr_correct}/{total})")
    print(f"Phase Detection Accuracy: {phase_acc:.2f}% ({phase_correct}/{total})")
    
    # Detailed Outlier Report
    outliers = comparison[comparison['Status'] == 'Review Required']
    if len(outliers) > 0:
        print(f"\nANOMALY DETECTION REPORT")
        print(f"Meters flagged for review: {len(outliers)}")
        for _, row in outliers.head(5).iterrows():
            print(f" - {row['MeterID']}: Hybrid Score {row['HybridScore']} | Match Quality: {row['Correlation']}")

    print(f"\nValidation Completed successfully.")

if __name__ == "__main__":
    dataset = 'sample_grid_data_3phase.xlsx'
    if not os.path.exists(dataset):
        print(f"File {dataset} not found. Please generate it first.")
    else:
        run_validation(dataset)
