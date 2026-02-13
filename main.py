# Complete AI Network Monitoring System with XAI + Web3
# Requirements: pip install scikit-learn shap pandas numpy web3 streamlit

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler, LabelEncoder
import shap
from web3 import Web3
import json
import streamlit as st
from datetime import datetime
import hashlib

class NetworkMonitor:
    def __init__(self):
        # Web3 setup (Infura or local node)
        self.w3 = Web3(Web3.HTTPProvider('https://sepolia.infura.io/v3/YOUR_INFURA_KEY'))
        self.contract_address = '0x...'  # Deployed smart contract
        self.abi = [...]  # Your ABI
        self.contract = self.w3.eth.contract(address=self.contract_address, abi=self.abi)
        
        self.scaler = StandardScaler()
        self.model = IsolationForest(contamination=0.1, random_state=42)
        self.explainer = None
        self.le = LabelEncoder()
        self.is_trained = False
    
    def generate_sample_data(self, n_samples=10000):
        """Generate realistic network traffic data"""
        np.random.seed(42)
        
        # Normal traffic
        data = {
            'src_ip': np.random.choice(['192.168.1.' + str(i) for i in range(1, 256)], n_samples),
            'dst_ip': np.random.choice(['10.0.0.' + str(i) for i in range(1, 256)], n_samples//10),
            'protocol': np.random.choice(['TCP', 'UDP', 'ICMP'], n_samples),
            'bytes_out': np.random.normal(50000, 10000, n_samples),
            'bytes_in': np.random.normal(30000, 8000, n_samples),
            'duration': np.random.exponential(60, n_samples),
            'packets': np.random.poisson(100, n_samples),
            'conn_per_sec': np.random.normal(5, 2, n_samples)
        }
        
        df = pd.DataFrame(data)
        
        # Inject anomalies (10%)
        n_anomalies = int(0.1 * n_samples)
        anomaly_indices = np.random.choice(df.index, n_anomalies, replace=False)
        
        # Data theft: high outbound
        df.loc[anomaly_indices[:n_anomalies//4], 'bytes_out'] *= 20
        
        # Virus download: high inbound + long duration
        df.loc[anomaly_indices[n_anomalies//4:2*n_anomalies//4], 'bytes_in'] *= 15
        df.loc[anomaly_indices[n_anomalies//4:2*n_anomalies//4], 'duration'] *= 10
        
        # Scanning: high conn/sec
        df.loc[anomaly_indices[2*n_anomalies//4:], 'conn_per_sec'] *= 50
        
        return df
    
    def preprocess(self, df):
        """Feature engineering and preprocessing"""
        features = ['bytes_out', 'bytes_in', 'duration', 'packets', 'conn_per_sec']
        
        # Encode categorical
        df['protocol_enc'] = self.le.fit_transform(df['protocol'])
        features.append('protocol_enc')
        
        # Log transform skewed features
        for col in ['bytes_out', 'bytes_in', 'duration']:
            df[col] = np.log1p(df[col])
        
        X = df[features]
        X_scaled = self.scaler.fit_transform(X)
        
        return X_scaled, features, df
    
    def train(self, df):
        """Train model and XAI explainer"""
        X_scaled, features, df_processed = self.preprocess(df)
        
        self.model.fit(X_scaled)
        self.explainer = shap.Explainer(self.model, X_scaled)
        
        self.feature_names = features
        self.is_trained = True
        return df_processed
    
    def predict(self, X_scaled):
        """Get predictions and explanations"""
        predictions = self.model.predict(X_scaled)
        scores = self.model.decision_function(X_scaled)
        
        # Explain anomalies only
        anomaly_indices = np.where(predictions == -1)[0]
        if len(anomaly_indices) > 0:
            shap_values = self.explainer(anomaly_indices[0:10])  # Top 10
        else:
            shap_values = None
            
        return predictions, scores, shap_values
    
    def log_to_web3(self, anomaly_data):
        """Log anomaly to blockchain"""
        if not self.w3.is_connected():
            print("Web3 not connected, skipping blockchain log")
            return
        
        event_hash = hashlib.sha256(
            str(anomaly_data).encode()
        ).hexdigest()
        
        # Log to smart contract
        txn = self.contract.functions.logAnomaly(
            event_hash,
            anomaly_data['timestamp'],
            anomaly_data['src_ip'],
            anomaly_data['reason']
        ).build_transaction({
            'from': self.w3.eth.default_account,
            'gas': 200000,
            'gasPrice': self.w3.to_wei('20', 'gwei'),
            'nonce': self.w3.eth.get_transaction_count(self.w3.eth.default_account)
        })
        
        print(f"Logged to Web3: {event_hash}")

def main():
    st.title("🛡️ AI Network Monitor with XAI + Web3")
    
    monitor = NetworkMonitor()
    
    # Sidebar controls
    st.sidebar.header("Controls")
    generate_data = st.sidebar.button("Generate Sample Data")
    train_model = st.sidebar.button("Train Model")
    detect_anomalies = st.sidebar.button("Run Detection")
    
    # Main app
    if generate_data:
        with st.spinner("Generating network traffic..."):
            df = monitor.generate_sample_data(5000)
            st.session_state.df = df
            st.success("✅ Data generated!")
            st.dataframe(df.head())
    
    if 'df' in st.session_state and train_model:
        with st.spinner("Training Isolation Forest + XAI..."):
            df_processed = monitor.train(st.session_state.df)
            st.session_state.monitor = monitor
            st.session_state.df_processed = df_processed
            st.success("✅ Model trained!")
    
    if 'monitor' in st.session_state and detect_anomalies:
        with st.spinner("Detecting anomalies..."):
            X_scaled = monitor.scaler.transform(
                st.session_state.df_processed[monitor.feature_names]
            )
            predictions, scores, shap_values = monitor.predict(X_scaled)
            
            st.session_state.predictions = predictions
            st.session_state.scores = scores
            st.session_state.shap_values = shap_values
            
            # Show results
            results_df = st.session_state.df_processed.copy()
            results_df['anomaly'] = predictions
            results_df['score'] = scores
            
            st.subheader("📊 Detection Results")
            st.dataframe(results_df[results_df['anomaly'] == -1].head(10))
            
            # Web3 logging
            anomalies = results_df[results_df['anomaly'] == -1]
            for idx, row in anomalies.head().iterrows():
                monitor.log_to_web3({
                    'timestamp': datetime.now().isoformat(),
                    'src_ip': row['src_ip'],
                    'reason': f"High bytes_out: {row['bytes_out']:.1f}",
                    'score': row['score']
                })
    
    # XAI Visualization
    if 'shap_values' in st.session_state and st.session_state.shap_values is not None:
        st.subheader("🔍 Explainable AI - SHAP Analysis")
        shap.plots.waterfall(st.session_state.shap_values[0])
        st.pyplot()

if __name__ == "__main__":
    main()