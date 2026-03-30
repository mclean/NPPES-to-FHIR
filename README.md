# NPPES to FHIR Medplum Exporter

This is a graphical desktop tool built in Python that automatically fetches healthcare provider records from the official CMS NPPES API and exports them directly into the strict HL7 FHIR R4 Standard (as a `Transaction Bundle` of `Practitioner` resources) ready to be uploaded to Medplum.

## Features

- **Search by Location & Specialty**: Filter your pulls by City, State, and exact Provider Taxonomy.
- **Built-in Taxonomy Auto-Complete**: Features a one-click download of the entire official NUCC Provider Taxonomy database, populating a searchable dropdown menu with every valid medical specialty/classification.
- **Instant FHIR Mapping**: Automatically maps NPPES data fields (NPI, Name, Address, Gender) directly to standard `Practitioner` FHIR resources.
- **Medplum-Ready Bundles**: Wraps all generated practitioner resources into a `transaction` Bundle, meaning you can submit the file directly to your Medplum server to create/update all providers in one single API call.

## Installation

### Prerequisites

Ensure you have [Python 3.x](https://www.python.org/downloads/) installed.

### Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/NPPES-to-FHIR.git
   cd NPPES-to-FHIR
   ```

2. **Install requirements:**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

You can run the application directly by standard executing the `app.py` script:

```bash
python app.py
```

### Steps to Export

1. Open the UI.
2. (Optional but recommended) Click **"Download Taxonomy DB"** if the dropdown isn't populated. This downloads the latest official list of taxonomy strings natively into the application so you don't have to guess the correct terminology!
3. Enter your target **City** and **State** (e.g. `Dallas`, `TX`).
4. Set the **Result Limit** (max 1000).
5. Open the dropdown to select a **Taxonomy/Specialty** (e.g. `Physical Therapist`, `Cardiovascular Disease`).
6. Click **Fetch & Export to FHIR Bundle**. The app will do the heavy lifting and ask where you'd like to save the resulting dataset.

### Medplum Integration

The generated `.json` files are FHIR `transaction` bundles. You can simply `POST` this payload to the base URL of your FHIR server (e.g., Medplum). The server will execute it as a single transaction and create the `Practitioner` records natively.

## Structure

- `app.py`: The Main Tkinter User Interface and API Extractor logic.
- `nppes_to_fhir.py`: A lightweight, headless CLI version of the extraction logic.

## License

MIT
