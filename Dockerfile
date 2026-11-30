# Python 3.12 ബേസ് ഇമേജ് ഉപയോഗിക്കുന്നു
FROM python:3.12-slim

# കണ്ടെയ്‌നറിനുള്ളിൽ /app എന്ന ഫോൾഡർ ഉണ്ടാക്കുന്നു
WORKDIR /app

# ആവശ്യമായ ലൈബ്രറികൾ ഇൻസ്റ്റാൾ ചെയ്യുന്നു
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# പ്രോജക്റ്റ് ഫയലുകൾ കോപ്പി ചെയ്യുന്നു
COPY . .

# Streamlit പോർട്ട് തുറക്കുന്നു
EXPOSE 8501

# ആപ്പ് റൺ ചെയ്യുന്നു
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
