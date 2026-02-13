from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import io
from processing_engine import GridMappingEngine

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = GridMappingEngine()

@app.get("/")
def read_root():
    return {"message": "Smart Meter Mapping API is running"}

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Invalid file format. Please upload an Excel file.")
    
    try:
        content = await file.read()
        # Read Excel - Assuming multiple sheets for Meters and Transformers
        # Or a single sheet with a specific format
        excel_data = pd.read_excel(io.BytesIO(content), sheet_name=None)
        
        if 'Meters' not in excel_data:
            raise HTTPException(status_code=400, detail="Excel must contain a 'Meters' sheet.")
        
        meter_df = excel_data['Meters']
        tx_df = excel_data.get('Transformers', None)
        tx_profiles = excel_data.get('Transformer_Voltages', None)
        
        # Process mapping
        results = engine.process_mapping(meter_df, tx_df, tx_profiles)
        
        return {
            "status": "success",
            "results": results['mapping'],
            "grid_layout": results['grid_layout'],
            "correlation_matrix": results['correlation_matrix'],
            "summary": {
                "total_meters": len(meter_df['MeterID'].unique()),
                "total_transformers": len(tx_df['TransformerID'].unique()) if tx_df is not None else 0
            }
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
