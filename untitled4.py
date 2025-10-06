import pandas as pd
import json,io
import os
from flask import Flask,request,render_template_string,jsonify
from dotenv import load_dotenv
import sys
import requests
from dotenv import load_dotenv

fin=pd.read_csv("new_data.csv")
data_markdown = fin.to_markdown(index=False)

print(data_markdown)

import pandas as pd
import io
import json
import requests
from flask import Flask, request, jsonify, render_template_string
from functools import lru_cache

# --- Configuration and Data ---

# Replace with the actual API key provided by the execution environment
API_KEY = ""    
GEMINI_MODEL = "gemini-2.5-flash-preview-05-20"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={API_KEY}"

# Cleaned data string (used for demonstration purposes)
FINANCIAL_DATA_CSV = """
ticker,filing_date,total_revenue,net_income,total_assets,total_liabilities,operating_cash_flow
MSFT,7/30/2025,281724000000,101832000000,619003000000,275524000000,136162000000
MSFT,7/30/2024,245122000000,88136000000,512163000000,243686000000,118548000000
MSFT,7/27/2023,211915000000,72361000000,411976000000,205753000000,87582000000
AAPL,11/1/2024,391035000000,93736000000,364980000000,308030000000,118254000000
AAPL,11/3/2023,383285000000,96995000000,352583000000,290437000000,110543000000
AAPL,10/28/2022,394328000000,99803000000,352755000000,302083000000,122151000000
TSLA,1/30/2025,97690000000,7091000000,122070000000,48390000000,1450000000
TSLA,1/29/2024,96773000000,14997000000,106618000000,43009000000,1084000000
TSLA,1/31/2023,81462000000,12556000000,82338000000,36440000000,754000000
"""

# The cache ensures the DataFrame is loaded and processed only once
@lru_cache(maxsize=1)
def load_and_prepare_data():
    """Loads CSV data into a clean Pandas DataFrame for LLM prompting."""
    df = pd.read_csv(io.StringIO(FINANCIAL_DATA_CSV))
    # Convert numerical columns to readable format for LLM
    for col in df.columns:
        if df[col].dtype in ['float64', 'int64'] and col not in ['filing_date']:
            df[col] = (df[col] / 1e9).round(2).astype(str) + 'B' # Convert to Billions
    
    # Format the data as a clean Markdown table string for the LLM
    data_markdown = df.to_markdown(index=False)
    return data_markdown, df

app = Flask(__name__)

# --- Frontend HTML Template (using Tailwind CSS for styling) ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Financial Analyst Chatbot</title>
    <!-- Tailwind CSS CDN -->
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
        body { font-family: 'Inter', sans-serif; background-color: #f7fafc; }
        .chat-bubble { max-width: 85%; }
        .user-bubble { background-color: #3b82f6; color: white; border-bottom-right-radius: 0; }
        .ai-bubble { background-color: #e5e7eb; color: #1f2937; border-bottom-left-radius: 0; }
    </style>
</head>
<body class="min-h-screen flex flex-col items-center p-4 sm:p-8">
    <div class="w-full max-w-4xl bg-white rounded-xl shadow-2xl p-6 md:p-10">
        <header class="text-center mb-8">
            <h1 class="text-3xl font-bold text-gray-800">Financial Data Chatbot</h1>
            <p class="text-gray-500 mt-1">Ask questions about MSFT, AAPL, and TSLA's financial performance (Data from 2022-2025).</p>
        </header>

        <!-- Visualization Area -->
        <div id="vis-container" class="mb-8 p-4 bg-blue-50 border-l-4 border-blue-500 rounded-lg shadow-inner">
            <h2 class="text-xl font-semibold text-blue-800 mb-4">Latest Total Revenue (in Billions)</h2>
            <svg id="revenue-chart" width="100%" height="200" viewBox="0 0 500 200" class="bg-white rounded-lg p-2"></svg>
        </div>

        <!-- Chat Area -->
        <div id="chat-box" class="h-96 overflow-y-auto border border-gray-200 rounded-lg p-4 space-y-4 mb-6 bg-gray-50">
            <!-- Initial AI Welcome Message -->
            <div class="flex justify-start">
                <div class="chat-bubble ai-bubble p-3 rounded-xl shadow-md">
                    Hello! I'm your AI Financial Analyst. The data is loaded. Try asking: "Compare the net income of MSFT and AAPL in 2024" or "What's the trend for TSLA's total assets?"
                </div>
            </div>
        </div>

        <!-- Input Area -->
        <div class="flex space-x-3">
            <input type="text" id="user-input" placeholder="Ask your financial question..." class="flex-grow p-3 border border-gray-300 rounded-lg focus:ring-blue-500 focus:border-blue-500 transition duration-150 shadow-sm">
            <button id="send-btn" class="px-6 py-3 bg-blue-600 text-white font-semibold rounded-lg hover:bg-blue-700 transition duration-150 shadow-md disabled:bg-gray-400">
                Send
            </button>
        </div>
        
        <!-- Loading Indicator -->
        <p id="loading-indicator" class="mt-4 text-center text-sm text-gray-500 hidden">Analyzing data, please wait...</p>
    </div>

    <script>
        const chatBox = document.getElementById('chat-box');
        const userInput = document.getElementById('user-input');
        const sendBtn = document.getElementById('send-btn');
        const loadingIndicator = document.getElementById('loading-indicator');
        const revenueChart = document.getElementById('revenue-chart');

        // --- Visualization Logic (Simple SVG Bar Chart) ---
        function renderChart() {
            // Data for the chart (Ticker: Revenue in Billions)
            // This data is pre-processed on the backend for simplicity in the frontend
            const rawData = [
                { ticker: 'MSFT', revenue: 281.72, color: '#3b82f6' },
                { ticker: 'AAPL', revenue: 391.03, color: '#ef4444' },
                { ticker: 'TSLA', revenue: 97.69, color: '#22c55e' }
            ];

            const SVG_WIDTH = 500;
            const SVG_HEIGHT = 200;
            const MAX_REVENUE = Math.max(...rawData.map(d => d.revenue));
            const BAR_WIDTH = 80;
            const BAR_SPACING = 50;
            const Y_SCALE = SVG_HEIGHT / (MAX_REVENUE * 1.2); // Scale with some padding

            revenueChart.innerHTML = ''; // Clear existing chart

            rawData.forEach((data, index) => {
                const x = index * (BAR_WIDTH + BAR_SPACING) + 40;
                const barHeight = data.revenue * Y_SCALE;
                const y = SVG_HEIGHT - barHeight;

                // 1. Draw Bar
                const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
                rect.setAttribute('x', x);
                rect.setAttribute('y', y);
                rect.setAttribute('width', BAR_WIDTH);
                rect.setAttribute('height', barHeight);
                rect.setAttribute('fill', data.color);
                rect.setAttribute('rx', 8); // Rounded corners
                revenueChart.appendChild(rect);

                // 2. Draw Ticker Label
                const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
                label.setAttribute('x', x + BAR_WIDTH / 2);
                label.setAttribute('y', SVG_HEIGHT - 5);
                label.setAttribute('text-anchor', 'middle');
                label.setAttribute('fill', '#4b5563');
                label.setAttribute('font-weight', 'bold');
                label.textContent = data.ticker;
                revenueChart.appendChild(label);
                
                // 3. Draw Value Label
                const valueLabel = document.createElementNS("http://www.w3.org/2000/svg", "text");
                valueLabel.setAttribute('x', x + BAR_WIDTH / 2);
                valueLabel.setAttribute('y', y - 5);
                valueLabel.setAttribute('text-anchor', 'middle');
                valueLabel.setAttribute('fill', data.color);
                valueLabel.setAttribute('font-size', '14');
                valueLabel.textContent = '$' + data.revenue.toFixed(1) + 'B';
                revenueChart.appendChild(valueLabel);
            });
        }
        
        // --- Chat Interaction Logic ---
        function addMessage(text, sender) {
            const messageDiv = document.createElement('div');
            messageDiv.className = `flex ${sender === 'user' ? 'justify-end' : 'justify-start'}`;
            
            const bubbleDiv = document.createElement('div');
            bubbleDiv.className = `chat-bubble p-3 rounded-xl shadow-md ${sender === 'user' ? 'user-bubble' : 'ai-bubble'}`;
            
            // Convert markdown (basic support for bold/italic/newlines)
            // FIX: Corrected backslash escaping for RegExp within Python multiline string (4 backslashes required for two literal backslashes in JS string).
            let formattedText = text.replace(new RegExp('\\\\*\\\\*(.*?)\\\\*\\\\*', 'g'), '<strong>$1</strong>');
            formattedText = formattedText.replace(new RegExp('\\\\*(.*?)\\\\*', 'g'), '<em>$1</em>');
            formattedText = formattedText.replace(/\n/g, '<br>');

            bubbleDiv.innerHTML = formattedText;
            messageDiv.appendChild(bubbleDiv);
            chatBox.appendChild(messageDiv);
            
            // Scroll to the latest message
            chatBox.scrollTop = chatBox.scrollHeight;
        }

        async function sendMessage() {
            console.log('--- Attempting to send message ---'); // Diagnostic log
            const userText = userInput.value.trim();
            
            if (!userText) {
                console.warn('Input field is empty. Aborting send.'); // Diagnostic log for empty input
                return;
            }

            // 1. Display user message and clear input
            addMessage(userText, 'user');
            userInput.value = '';
            
            // 2. Disable input and show loading
            sendBtn.disabled = true;
            loadingIndicator.classList.remove('hidden');
            console.log('Initiating fetch request for:', userText); // Diagnostic log before fetch

            try {
                // Fetch the response from the Flask backend
                const response = await fetch('/chat', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ message: userText })
                });

                if (!response.ok) {
                    throw new Error(`HTTP error! Status: ${response.status}`);
                }

                const data = await response.json();
                addMessage(data.response, 'ai');

            } catch (error) {
                console.error('Error fetching chat response:', error);
                addMessage("Sorry, I encountered an error while analyzing the data. Please check the console (F12) for details.", 'ai');
            } finally {
                // 3. Re-enable input and hide loading
                sendBtn.disabled = false;
                loadingIndicator.classList.add('hidden');
                userInput.focus();
            }
        }

        sendBtn.addEventListener('click', sendMessage);
        userInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });

        // Initialize the chart when the page loads
        document.addEventListener('DOMContentLoaded', renderChart);

    </script>
</body>
</html>
"""


load_dotenv("sth.env")

GOOGLE_API_KEY=os.getenv("GOOGLE_API_KEY")
GEMINI_MODEL="gemini-2.0-flash"
API_URL=f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GOOGLE_API_KEY}"

app=Flask(__name__)

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route("/chat",methods=["POST"])
def chat():
    data=request.get_json()
    
    user_message=data.get("message")
    
    if not user_message:
        return f"Error:No message provided"
    
    system_prompt="""
    You are a helpful financial analyst. 
    You have been tasked with providing financial insights depending on some financial information given to you
    You will be given some data about MSFT,AAPL,TSLA including Total Revenue, Total libalities, etc.
    MAKE SURE to only rely on the data that will be given to you. If you can't find a compelling answer,
    please say so.
    MAKE SURE to keep a professional and clear tone.
    The figures will be in millions. Convert them to billions before returning an answer.
    

    """
    llm_prompt=f"""
    Financial Data: {data_markdown},
    
    User Message: {user_message}
    
    """
    
    payload={
        "contents":llm_prompt,
        "system instructions":system_prompt
        ,
        }
    
    response=requests.post(API_URL,headers={"Content-Type":"application/json"},
                           json=payload,timeout=15)
    response.raise_for_status()
    
    result=response.json()
    print (result)
    
    
    

if __name__ == '__main__':
    # Flask runs on port 5000 by default
    app.run(debug=True, use_reloader=False, host='0.0.0.0')
    
    
    
    