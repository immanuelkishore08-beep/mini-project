# Deep Learning Project Instructions

This repository contains a deep learning/data science project focused on flight data analysis, delay prediction, and passenger satisfaction classification.

## Project Structure & Data
The workspace is organized into a standard data science structure. AI agents should reference these paths:

- **Raw Data** (`data/raw/`):
  - `flights.csv`: Flight delay information (formerly `Flight Delays.csv`).
  - `routes.csv`: Network data (Source/Dest IDs).
  - `airports.csv`: Airport metadata (IDs, codes).
  - `satisfaction_train.csv` & `_test.csv`: Passenger satisfaction data.

- **Processed Data** (`data/processed/`):
  - Contains cleaned and scaled CSVs ready for modeling.

- **Notebooks** (`notebooks/`):
  - `00_preprocessing.ipynb`: Data cleaning pipeline.
  - `00_passenger_satisfaction.ipynb`: Satisfaction classification model.
  - `01_delay_prediction.ipynb`: Flight delay regression/classification.
  - `02_cascade_prediction.ipynb`: Network/GNN analysis.
  - `03_data_exploration.ipynb`: EDA.

- **Source Code** (`src/`):
  - Reusable modules for analysis, routing, and UI.

## Tech Stack & Conventions
- **Language**: Python 3.10+
- **Data Manipulation**: Pandas, NumPy (for tabular data)
- **Visualization**: Matplotlib, Seaborn (for EDA)
- **Machine Learning**: Scikit-learn (preprocessing, baselines)
- **Deep Learning**: TensorFlow / Keras (Preferred framework)
  - use `tf.keras.Sequential` for simple baselines
  - use Functional API for complex multi-input models (e.g., combining routes + delays)

## Specific Modeling Goals

### 1. Flight Delay Prediction
- **Task**: Regression (predicting `Dep_Delay` minutes) or Binary Classification (`DepDel15`).
- **Approach**:
  - Feature Engineering: Extract hour, day of week, airline, and origin/dest embeddings.
  - Model: Deep Feed-Forward Networks or RNNs (LSTMs) if treating as time-series.
  - Loss: `mse` for regression, `binary_crossentropy` for classification.

### 2. Passenger Satisfaction
- **Task**: Binary Classification (`satisfaction`).
- **Approach**:
  - Input: Customer demographics and service ratings.
  - Preprocessing: One-Hot Encode categorical variables, Scale numericals.
  - Model: Dense Neural Networks with Dropout for regularization.
  - Metrics: Accuracy, AUC, Precision, Recall.

### 3. Route Optimization
- **Task**: Network Analysis & Pathfinding.
- **Approach**:
  - **Tooling**: NetworkX for graph construction (`routes.csv`).
  - **Graph Neural Networks (GNNs)**: Consider `tf-gnn` or `Spektral` if applying DL to graph structures.
  - **Analysis**: Degree centrality for hub identification, shortest path algorithms for routing.

## Critical Workflows

### 1. Data Loading
- Always inspect column names after loading; some CSVs may have leading/trailing whitespace.
- Handle missing values:
  - `Arrival Delay in Minutes` in satisfaction data often has NaNs.
  - Check for mixed types in IDs.

### 2. Preprocessing
- **Categorical**: Use One-Hot Encoding or Label Encoding for columns like `Gender`, `Customer Type`, `Type of Travel`, `Class`.
- **Scaling**: Standardize or Normalize numerical features (`Age`, `Flight Distance`) before feeding into Neural Networks.
- **Target**: Encode `satisfaction` labels to binary (0/1).

### 3. Model Development
- Start with Exploratory Data Analysis (EDA) in Jupyter Notebooks.
- Establish a baseline model (e.g., Logistic Regression or Random Forest) before Deep Learning.
- For Deep Learning:
  - Use clear architecture definitions.
  - Implement callbacks (EarlyStopping, ModelCheckpoint).
  - Track validation metrics (Accuracy, AUC, F1-score).

## Common Patterns
- **CSV Reading**: `df = pd.read_csv('path/to/file.csv')`
- **Missing Values**: `df['Arrival Delay in Minutes'].fillna(df['Arrival Delay in Minutes'].mean(), inplace=True)`
- **Evaluation**: Use confusion matrices and ROC curves for classification tasks.
