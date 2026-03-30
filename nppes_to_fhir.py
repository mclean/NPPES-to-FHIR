import requests
import json

def fetch_and_convert_nppes():
    # 1. Target Parameters (You can change this to any US City/Specialty)
    city = "Dallas"
    state = "TX"
    taxonomy = "Limb Salvage"
    limit = 50
    
    # CMS NPPES Public API Endpoint
    url = f"https://npiregistry.cms.hhs.gov/api/?version=2.1&city={city}&state={state}&taxonomy_description={taxonomy}&limit={limit}"
    
    print(f"Fetching real doctors from NPPES API: {city}, {state}...")
    
    try:
        response = requests.get(url)
        data = response.json()
    except Exception as e:
        print(f"Error fetching data: {e}")
        return
        
    # 2. Set up the FHIR Transaction Bundle
    # This is the exact format Medplum requires for batch uploads
    fhir_bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": []
    }
    
    # 3. Loop through results and translate to FHIR R4 format
    for provider in data.get("results", []):
        # We only want humans (NPI-1), not organizations (NPI-2) for Practitioner profiles
        if provider.get("enumeration_type") != "NPI-1":
            continue
            
        npi = provider.get("number")
        basic = provider.get("basic", {})
        addresses = provider.get("addresses", [])
        
        # Build the exact Practitioner Resource Medplum expects
        practitioner = {
            "resourceType": "Practitioner",
            "active": True,
            "identifier": [
                {
                    "system": "http://hl7.org/fhir/sid/us-npi",
                    "value": str(npi)
                }
            ],
            "name": [
                {
                    "use": "official",
                    "family": basic.get("last_name", "").title(),
                    "given": [basic.get("first_name", "").title()],
                    "prefix": [basic.get("credential", "")] if basic.get("credential") else []
                }
            ],
            "gender": "male" if basic.get("gender") == "M" else "female" if basic.get("gender") == "F" else "unknown",
            "address": []
        }
        
        # Add their real-world practice address
        if addresses:
            # Usually the primary practice location is the first address
            primary_address = addresses[0]
            practitioner["address"].append({
                "use": "work",
                "line": [primary_address.get("address_1", "").title()],
                "city": primary_address.get("city", "").title(),
                "state": primary_address.get("state", ""),
                "postalCode": primary_address.get("postal_code", "")[:5] # standard 5-digit zip
            })
            
        # Add this Practitioner to our Medplum Upload Bundle
        fhir_bundle["entry"].append({
            "resource": practitioner,
            "request": {
                "method": "POST",
                "url": "Practitioner" # Tells Medplum to create this record
            }
        })
        
    # 4. Save to a local JSON file
    filename = f"real_{city.lower()}_LimbSalvage_bundle.json"
    with open(filename, "w") as f:
        json.dump(fhir_bundle, f, indent=2)
        
    print(f"✅ Success! Converted {len(fhir_bundle['entry'])} real doctors into FHIR format.")
    print(f"Saved to: {filename}")

if __name__ == "__main__":
    fetch_and_convert_nppes()
