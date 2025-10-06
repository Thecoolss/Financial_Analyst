import pandas as pd
import json,io
import os
from flask import Flask,request,render_template_string,jsonify
from dotenv import load_dotenv
import sys
import os

# Get the directory of the current file
current_dir = os.path.dirname(os.path.abspath(__file__))

# Add that directory to the system path
sys.path.append(current_dir)
print(load_dotenv("sth.env"))
current_directory = os.getcwd()
contents = os.listdir(current_directory)

# 3. Print the contents
print("Contents of the directory:")
for item in contents:
    print(item)
GEMINI_MODEL="google-2.0-flash"
df=pd.read_csv("financial_data.csv")
imp_columns=["total_revenue",	"net_income"	,"total_assets",	"total_liabilities",	"operating_cash_flow"]
for col in imp_columns:
  df[f"Change in {col}"]=df.groupby("ticker")[f"{col}"].pct_change()*(-100)
  df[f"Change in {col}"]=df[f"Change in {col}"].fillna(0)
#API_URL=f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GOOGLE_API_KEY}"
print(df)
output_filename = 'my_data.csv'

# Save the file
df.to_csv(output_filename, index=False)

# Print the full path where the file was saved
current_directory = os.getcwd()
full_path = os.path.join(current_directory, output_filename)

print(f"File should be created here: {full_path}")



