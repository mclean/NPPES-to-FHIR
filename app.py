import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import json
import csv
import os
import requests

TAXONOMY_URL = "https://nucc.org/images/stories/CSV/nucc_taxonomy_251.csv"
CSV_FILE = "nucc_taxonomy.csv"

class FHIRExporterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("NPPES to FHIR Medplum Exporter")
        self.root.geometry("650x450")
        
        self.taxonomies = self.load_taxonomies()
        self.setup_ui()
        
        if not os.path.exists(CSV_FILE):
            self.status_var.set("Taxonomy CSV not found. Click 'Download Taxonomy DB' to populate dropdown.")

    def load_taxonomies(self):
        tax_set = set()
        tax_set.update(["Cardiovascular Disease", "Vascular Surgery", "Limb Salvage", "Cardiology"])
        
        if os.path.exists(CSV_FILE):
            try:
                with open(CSV_FILE, "r", encoding="utf-8", errors="ignore") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        cls = row.get("Classification", "").strip()
                        spec = row.get("Specialization", "").strip()
                        if spec:
                            tax_set.add(spec)
                        elif cls:
                            tax_set.add(cls)
            except Exception as e:
                print(f"Error loading taxonomy CSV: {e}")
                
        return sorted(list(tax_set))

    def setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Grid layout for form fields
        ttk.Label(main_frame, text="City:").grid(row=0, column=0, sticky=tk.W, pady=10)
        self.city_var = tk.StringVar(value="Dallas")
        ttk.Entry(main_frame, textvariable=self.city_var, width=30).grid(row=0, column=1, sticky=tk.W, pady=10)
        
        ttk.Label(main_frame, text="State (2-letter code):").grid(row=1, column=0, sticky=tk.W, pady=10)
        self.state_var = tk.StringVar(value="TX")
        ttk.Entry(main_frame, textvariable=self.state_var, width=10).grid(row=1, column=1, sticky=tk.W, pady=10)
        
        ttk.Label(main_frame, text="Result Limit:").grid(row=2, column=0, sticky=tk.W, pady=10)
        self.limit_var = tk.IntVar(value=50)
        ttk.Spinbox(main_frame, from_=1, to=1000, textvariable=self.limit_var, width=10).grid(row=2, column=1, sticky=tk.W, pady=10)
        
        # Taxonomy Area
        ttk.Label(main_frame, text="Taxonomy / Specialty:").grid(row=3, column=0, sticky=tk.W, pady=10)
        
        tax_frame = ttk.Frame(main_frame)
        tax_frame.grid(row=3, column=1, sticky=tk.W, pady=10)
        
        self.taxonomy_var = tk.StringVar(value="Physical Therapist")
        self.taxonomy_combo = ttk.Combobox(tax_frame, textvariable=self.taxonomy_var, values=self.taxonomies, width=35)
        self.taxonomy_combo.pack(side=tk.LEFT)
        
        self.download_btn = ttk.Button(tax_frame, text="Download Taxonomy DB", command=self.download_db)
        self.download_btn.pack(side=tk.LEFT, padx=5)
        
        if os.path.exists(CSV_FILE):
            self.download_btn.config(state=tk.DISABLED)

        # Export Button
        self.export_btn = ttk.Button(main_frame, text="Fetch & Export to FHIR Bundle", command=self.start_export)
        self.export_btn.grid(row=4, column=0, columnspan=2, pady=25)
        
        # Status
        self.status_var = tk.StringVar(value="Ready.")
        self.status_label = ttk.Label(main_frame, textvariable=self.status_var, font=("Arial", 10, "italic"))
        self.status_label.grid(row=5, column=0, columnspan=2)

    def download_db(self):
        self.download_btn.config(state=tk.DISABLED)
        self.status_var.set("Downloading taxonomy database. Please wait...")
        
        def download_thread():
            try:
                response = requests.get(TAXONOMY_URL, stream=True)
                response.raise_for_status()
                with open(CSV_FILE, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                self.root.after(0, self.download_complete, True, "Download successful.")
            except Exception as e:
                self.root.after(0, self.download_complete, False, f"Error: {e}")
                
        threading.Thread(target=download_thread, daemon=True).start()

    def download_complete(self, success, message):
        if success:
            self.taxonomies = self.load_taxonomies()
            self.taxonomy_combo['values'] = self.taxonomies
            self.status_var.set(f"Ready. Taxonomy database loaded.")
            messagebox.showinfo("Download Complete", "Taxonomy database has been successfully downloaded. Dropdown populated.")
        else:
            self.download_btn.config(state=tk.NORMAL)
            self.status_var.set(message)
            messagebox.showerror("Download Failed", message)

    def start_export(self):
        city = self.city_var.get().strip()
        state = self.state_var.get().strip()
        taxonomy = self.taxonomy_var.get().strip()
        try:
            limit = int(self.limit_var.get())
        except ValueError:
            messagebox.showerror("Invalid Input", "Limit must be a number.")
            return

        if not city or not state or not taxonomy:
            messagebox.showerror("Missing Input", "City, State, and Taxonomy are required.")
            return

        suggested_filename = f"{city.lower()}_{taxonomy.replace(' ', '_').lower()}_bundle.json"
        suggested_filename = "".join(c for c in suggested_filename if c.isalnum() or c in ('_', '.', '-'))
        
        output_file = filedialog.asksaveasfilename(
            defaultextension=".json",
            initialfile=suggested_filename,
            title="Save FHIR Bundle As",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        
        if not output_file:
            return

        self.export_btn.config(state=tk.DISABLED)
        self.status_var.set("Fetching from NPPES API... Please wait.")
        
        threading.Thread(target=self.export_thread, args=(city, state, taxonomy, limit, output_file), daemon=True).start()

    def export_thread(self, city, state, taxonomy, limit, output_file):
        try:
            url = f"https://npiregistry.cms.hhs.gov/api/?version=2.1&city={city}&state={state}&taxonomy_description={taxonomy}&limit={limit}"
            response = requests.get(url, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            if "Errors" in data and data["Errors"]:
                error_msg = data["Errors"][0].get("description", "Unknown API Error")
                self.root.after(0, self.export_complete, False, 0, f"API Error: {error_msg}")
                return
                
            results = data.get("results", [])
            
            fhir_bundle = {
                "resourceType": "Bundle",
                "type": "transaction",
                "entry": []
            }
            
            for provider in results:
                if provider.get("enumeration_type") != "NPI-1":
                    continue
                    
                npi = provider.get("number")
                basic = provider.get("basic", {})
                addresses = provider.get("addresses", [])
                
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
                
                if addresses:
                    primary_address = addresses[0]
                    practitioner["address"].append({
                        "use": "work",
                        "line": [primary_address.get("address_1", "").title()],
                        "city": primary_address.get("city", "").title(),
                        "state": primary_address.get("state", ""),
                        "postalCode": primary_address.get("postal_code", "")[:5]
                    })
                    
                fhir_bundle["entry"].append({
                    "resource": practitioner,
                    "request": {
                        "method": "POST",
                        "url": "Practitioner"
                    }
                })
                
            count = len(fhir_bundle["entry"])
            
            with open(output_file, "w") as f:
                json.dump(fhir_bundle, f, indent=2)
                
            self.root.after(0, self.export_complete, True, count, f"Exported to {os.path.basename(output_file)}")
            
        except Exception as e:
            self.root.after(0, self.export_complete, False, 0, f"Error: {e}")

    def export_complete(self, success, count, message):
        self.export_btn.config(state=tk.NORMAL)
        if success:
            self.status_var.set(f"✅ Success! Converted {count} doctors. {message}")
            if count == 0:
                messagebox.showwarning("No Results", f"API returned 0 results for this city, state, and taxonomy.\n\nNote: taxonomy '{self.taxonomy_var.get()}' might not match API exactly.")
            else:
                messagebox.showinfo("Export Complete", f"Successfully converted {count} doctors into FHIR format.\n\n{message}")
        else:
            self.status_var.set("❌ Export failed.")
            messagebox.showerror("Export Failed", message)

if __name__ == "__main__":
    root = tk.Tk()
    app = FHIRExporterApp(root)
    root.mainloop()
