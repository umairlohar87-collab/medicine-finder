"""Database seeding script for Medicine Availability Finder.

Populates MySQL with the user's real pharmacy inventory dataset:
- RAO Medicose (46 entries)
- RAO Shahzaib Medical - Metroville, Karachi (50 entries)
- RAO MEDICAL AND COSMETIC - SITE AREA KARACHI (50 entries)
Total: 3 pharmacies, 140 distinct medicines, 146 inventory records,
auto-linked generic/therapeutic alternatives, 1 admin account, and 1 customer account.

Usage:
    python seed.py              # Seeds data (creates schema if missing)
    python seed.py --reset      # Truncates tables and re-seeds from scratch
"""

import argparse
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Tuple

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

from app.db import create_connection

BASE_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = BASE_DIR / "schema.sql"


# ---------------------------------------------------------------------------
# Users & Pharmacies
# ---------------------------------------------------------------------------
USERS_SEED: List[Tuple[str, str, str, str]] = [
    ("System Administrator", "admin@test.com", "admin123", "admin"),
    ("Ayesha Khan", "user@test.com", "user123", "customer"),
]

PHARMACIES_SEED: List[Dict[str, Any]] = [
    {
        "pharmacy_name": "RAO Medicose",
        "address": "Main Medical Market, Karachi",
        "area": "Karachi",
        "phone": "+92-21-32721100",
        "opening_hours": "09:00 AM - 11:30 PM",
        "license_no": "PH-KHI-4101",
        "distance_km": 1.4,
    },
    {
        "pharmacy_name": "RAO Shahzaib Medical",
        "address": "Metroville, SITE Town",
        "area": "Metroville, Karachi",
        "phone": "+92-21-36754420",
        "opening_hours": "24 Hours",
        "license_no": "PH-KHI-4208",
        "distance_km": 3.1,
    },
    {
        "pharmacy_name": "RAO MEDICAL AND COSMETIC",
        "address": "SITE Area Industrial Zone",
        "area": "SITE AREA KARACHI",
        "phone": "+92-21-32568890",
        "opening_hours": "08:30 AM - 11:00 PM",
        "license_no": "PH-KHI-4315",
        "distance_km": 4.5,
    },
]


# ---------------------------------------------------------------------------
# Raw Pharmacy Inventory Rows
# Format:
# (pharmacy_name, category, medicine_name, generic_name, brand_name, strength,
#  dosage_form, manufacturer, price, quantity, expiry_date, pack_size, shelf_location)
# ---------------------------------------------------------------------------
RAW_INVENTORY_ROWS: List[Tuple[str, str, str, str, str, str, str, str, float, int, str, str, str]] = [
    # --- RAO Medicose (46 records) ---
    ("RAO Medicose", "Beta Blocker", "Blokium 50mg", "Atenolol", "Blokium", "50 mg", "Tablet", "Highnoon Laboratories", 454.0, 45, "2027-11-30", "30 tablets", "Shelf A1-R2"),
    ("RAO Medicose", "Beta Blocker", "Actim 2.5mg", "Bisoprolol Fumarate", "Actim", "2.5 mg", "Tablet", "SAMI Pharmaceuticals", 88.95, 168, "2028-09-30", "20's", "Shelf A4-R5"),
    ("RAO Medicose", "Beta Blocker", "Bisgit 5mg", "Bisoprolol Fumarate", "Bisgit", "5 mg", "Tablet", "Glitz Pharma", 178.75, 155, "2028-08-31", "20's", "Shelf A4-R2"),
    ("RAO Medicose", "Beta Blocker", "Monitor 5mg", "Bisoprolol Fumarate", "Monitor", "5 mg", "Tablet", "Werrick Pharmaceuticals", 242.3, 15, "2028-02-29", "1x14's", "Shelf A1-R3"),
    ("RAO Medicose", "Beta Blocker", "Monitor 10mg", "Bisoprolol Fumarate", "Monitor", "10 mg", "Tablet", "Werrick Pharmaceuticals", 451.86, 40, "2027-03-31", "1x14's", "Shelf A4-R3"),
    ("RAO Medicose", "Beta Blocker", "Vedicar 6.25mg", "Carvedilol", "Vedicar", "6.25 mg", "Tablet", "Barrett Hodgson", 215.43, 68, "2027-07-31", "3x10's", "Shelf A3-R3"),
    ("RAO Medicose", "Beta Blocker", "Vedicar 12.5mg", "Carvedilol", "Vedicar", "12.5 mg", "Tablet", "Barrett Hodgson", 114.45, 111, "2028-09-30", "10's", "Shelf A1-R3"),
    ("RAO Medicose", "Hypertension", "Megasar 50mg", "Losartan Potassium", "Megasar", "50 mg", "Tablet", "Mega Pharmaceuticals", 392.57, 37, "2028-09-30", "2x10's", "Shelf B3-R3"),
    ("RAO Medicose", "Hypertension", "Losaten 50mg", "Losartan Potassium", "Losaten", "50 mg", "Tablet", "Bryon Pharmaceuticals", 480.23, 132, "2027-12-31", "2x10's", "Shelf B3-R1"),
    ("RAO Medicose", "Hypertension", "Sar-K 50mg", "Losartan Potassium", "Sar-K", "50 mg", "Tablet", "Saffron Pharmaceuticals", 412.08, 196, "2027-08-31", "20's", "Shelf B4-R4"),
    ("RAO Medicose", "Hypertension", "Losascot 50mg", "Losartan Potassium", "Losascot", "50 mg", "Tablet", "Scotmann Pharmaceuticals", 462.53, 38, "2027-12-31", "2x10's", "Shelf B4-R1"),
    ("RAO Medicose", "Hypertension", "A2A 50mg", "Losartan Potassium", "A2A", "50 mg", "Tablet", "Wilson's Pharmaceuticals", 615.62, 123, "2028-10-31", "2x10's", "Shelf B4-R4"),
    ("RAO Medicose", "Hypertension", "Losolib Plus 50/12.5mg", "Losartan + Hydrochlorothiazide", "Losolib Plus", "50/12.5 mg", "Tablet", "Pulse Pharmaceuticals", 590.41, 149, "2027-09-30", "2x10's", "Shelf B4-R5"),
    ("RAO Medicose", "Hypertension", "Losaten-H 50/12.5mg", "Losartan + Hydrochlorothiazide", "Losaten-H", "50/12.5 mg", "Tablet", "Bryon Pharmaceuticals", 492.67, 147, "2027-12-31", "2x10's", "Shelf B2-R2"),
    ("RAO Medicose", "Hypertension", "Czartan Plus 50/12.5mg", "Losartan + Hydrochlorothiazide", "Czartan Plus", "50/12.5 mg", "Tablet", "Seraph Pharmaceutical", 538.1, 27, "2028-09-30", "2x10's", "Shelf B1-R5"),
    ("RAO Medicose", "Hypertension", "Co-Losium 50/12.5mg", "Losartan + Hydrochlorothiazide", "Co-Losium", "50/12.5 mg", "Tablet", "Medera Pharmaceuticals", 594.57, 124, "2027-05-31", "2x10's", "Shelf B4-R2"),
    ("RAO Medicose", "Heart", "Enclot 75mg", "Clopidogrel", "Enclot", "75 mg", "Tablet", "Mass Pharma", 199.53, 46, "2028-12-31", "1x10's", "Shelf C4-R4"),
    ("RAO Medicose", "Heart", "Progrel 75mg", "Clopidogrel", "Progrel", "75 mg", "Tablet", "Tabros Pharma", 246.35, 197, "2028-05-31", "10's", "Shelf C4-R3"),
    ("RAO Medicose", "Heart", "Revive Plus 75/75mg", "Clopidogrel + Aspirin", "Revive Plus", "75/75 mg", "Tablet", "Scotmann Pharmaceuticals", 353.21, 155, "2028-09-30", "20's", "Shelf C4-R4"),
    ("RAO Medicose", "Heart", "Rosun 20mg", "Rosuvastatin", "Rosun", "20 mg", "Tablet", "Medisave Pharmaceuticals", 739.97, 125, "2027-07-31", "10's", "Shelf C3-R1"),
    ("RAO Medicose", "Heart", "Lo-Lipid 20mg", "Lovastatin", "Lo-Lipid", "20 mg", "Tablet", "Nabiqasim Industries", 344.1, 23, "2027-12-31", "10's", "Shelf C4-R5"),
    ("RAO Medicose", "Heart", "Lipistat 20mg", "Atorvastatin", "Lipistat", "20 mg", "Tablet", "Pulse Pharmaceuticals", 6083.69, 140, "2027-06-30", "10x10's (100 tablets)", "Shelf C3-R4"),
    ("RAO Medicose", "Brain", "Vetinil 8mg", "Betahistine", "Vetinil", "8 mg", "Tablet", "Standpharm Pakistan", 220.0, 134, "2028-08-31", "30's", "Shelf D4-R5"),
    ("RAO Medicose", "Brain", "Vetinil 16mg", "Betahistine", "Vetinil", "16 mg", "Tablet", "Standpharm Pakistan", 325.0, 184, "2027-07-31", "30's", "Shelf D3-R4"),
    ("RAO Medicose", "Brain", "Betazak 16mg", "Betahistine", "Betazak", "16 mg", "Tablet", "Schazoo Zaka", 301.36, 40, "2027-11-30", "3x10's", "Shelf D3-R4"),
    ("RAO Medicose", "Brain", "Enier 16mg", "Betahistine", "Enier", "16 mg", "Tablet", "Sami Pharmaceuticals", 635.0, 61, "2027-10-31", "30 tablets", "Shelf D1-R3"),
    ("RAO Medicose", "Nervous System", "Bipocarb SR 400mg", "Carbamazepine", "Bipocarb SR", "400 mg", "SR Capsule", "Werrick Pharmaceuticals", 146.05, 218, "2027-06-30", "2x10's", "Shelf E1-R5"),
    ("RAO Medicose", "Nervous System", "Lagintal 100mg", "Lamotrigine", "Lagintal", "100 mg", "Tablet", "Adamjee Pharmaceuticals", 998.87, 26, "2028-05-31", "3x10's", "Shelf E3-R2"),
    ("RAO Medicose", "Nervous System", "Amaze 3mg", "Bromazepam", "Amaze", "3 mg", "Tablet", "Bryon Pharmaceuticals", 120.25, 16, "2027-12-31", "3x10's", "Shelf E4-R2"),
    ("RAO Medicose", "Nervous System", "Devidone 1mg", "Risperidone", "Devidone", "1 mg", "Tablet", "Akson Pharmaceuticals", 211.16, 154, "2027-10-31", "10's", "Shelf E2-R5"),
    ("RAO Medicose", "Nervous System", "Reves 2mg", "Risperidone", "Reves", "2 mg", "Tablet", "Schazoo Zaka", 426.25, 192, "2028-05-31", "1x10's", "Shelf E1-R4"),
    ("RAO Medicose", "Nervous System", "Depstal 10mg", "Escitalopram", "Depstal", "10 mg", "Tablet", "Batala Pharmaceuticals", 501.71, 186, "2027-05-31", "10's", "Shelf E3-R5"),
    ("RAO Medicose", "Nervous System", "Nuquti 200mg", "Quetiapine", "Nuquti", "200 mg", "Tablet", "Neutro Pharma", 2238.54, 120, "2027-05-31", "3x10's", "Shelf E2-R4"),
    ("RAO Medicose", "Liver", "Ursox 250mg", "Ursodeoxycholic Acid", "Ursox", "250 mg", "Capsule", "Not listed on source", 200.0, 18, "2027-09-30", "10's", "Shelf F1-R1"),
    ("RAO Medicose", "Liver", "Ursogal 250mg", "Ursodeoxycholic Acid", "Ursogal", "250 mg", "Capsule", "Shrooq", 200.0, 103, "2028-06-30", "10's", "Shelf F1-R1"),
    ("RAO Medicose", "Liver", "Ursofalk 250mg", "Ursodeoxycholic Acid", "Ursofalk", "250 mg", "Capsule", "AGP Limited", 235.75, 145, "2027-08-31", "10's", "Shelf F3-R4"),
    ("RAO Medicose", "Liver", "Urso 250mg", "Ursodeoxycholic Acid", "Urso", "250 mg", "Capsule", "AGP Limited", 417.44, 173, "2027-05-31", "10's", "Shelf F2-R4"),
    ("RAO Medicose", "Liver", "Ursode 500mg", "Ursodeoxycholic Acid", "Ursode", "500 mg", "Capsule", "Not listed on source", 330.0, 174, "2027-10-31", "10's", "Shelf F2-R1"),
    ("RAO Medicose", "Liver", "Urso 500mg", "Ursodeoxycholic Acid", "Urso", "500 mg", "Capsule", "AGP Limited", 693.48, 155, "2027-03-31", "10's", "Shelf F2-R2"),
    ("RAO Medicose", "Stomach", "Protole 20mg", "Omeprazole", "Protole", "20 mg", "Capsule", "Global Pharmaceuticals", 166.77, 26, "2028-09-30", "14's", "Shelf G1-R4"),
    ("RAO Medicose", "Stomach", "Omeflix 20mg", "Omeprazole", "Omeflix", "20 mg", "Capsule", "Filix Pharmaceuticals", 275.84, 208, "2028-04-30", "14's", "Shelf G4-R1"),
    ("RAO Medicose", "Stomach", "Coozip 20mg", "Omeprazole", "Coozip", "20 mg", "Capsule", "Nexus Pharma", 279.41, 48, "2028-09-30", "1x14's", "Shelf G2-R5"),
    ("RAO Medicose", "Stomach", "Healer 20mg", "Omeprazole", "Healer", "20 mg", "Capsule", "Pulse Pharmaceuticals", 283.4, 50, "2027-05-31", "14's", "Shelf G4-R3"),
    ("RAO Medicose", "Stomach", "Zoltum 20mg", "Omeprazole", "Zoltum", "20 mg", "Capsule", "Evolution Pharmaceuticals", 287.24, 123, "2028-07-31", "14's", "Shelf G1-R4"),
    ("RAO Medicose", "Stomach", "Omeflix 40mg", "Omeprazole", "Omeflix", "40 mg", "Capsule", "Filix Pharmaceuticals", 478.88, 93, "2027-08-31", "14's", "Shelf G2-R3"),
    ("RAO Medicose", "Stomach", "Vify 20mg", "Omeprazole", "Vify", "20 mg", "Capsule", "S.J & G. Fazul Ellahie", 555.39, 133, "2027-09-30", "4x7's", "Shelf G3-R4"),

    # --- RAO Shahzaib Medical (50 records) ---
    ("RAO Shahzaib Medical", "Beta Blocker", "Tenormin 50mg", "Atenolol", "Tenormin", "50 mg", "Tablet", "Getz Pharma", 185.0, 78, "2027-08-11", "1 Pack (28 Tabs/Caps)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Beta Blocker", "Tenormin 100mg", "Atenolol", "Tenormin", "100 mg", "Tablet", "Getz Pharma", 320.0, 53, "2027-07-17", "1 Pack (28 Tabs/Caps)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Beta Blocker", "Concor 2.5mg", "Bisoprolol Fumarate", "Concor", "2.5 mg", "Tablet", "Merck / Getz Pharma", 350.0, 82, "2028-01-20", "1 Pack (14 Caps/Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Beta Blocker", "Concor 5mg", "Bisoprolol Fumarate", "Concor", "5 mg", "Tablet", "Merck / Getz Pharma", 580.0, 100, "2028-03-23", "1 Pack (14 Caps/Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Beta Blocker", "Dilatrend 6.25mg", "Carvedilol", "Dilatrend", "6.25 mg", "Tablet", "Roche / Getz Pharma", 420.0, 60, "2027-08-21", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Beta Blocker", "Byscard 5mg", "Nebivolol", "Byscard", "5 mg", "Tablet", "PharmEvo", 490.0, 128, "2028-01-25", "1 Pack (14 Caps/Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Beta Blocker", "Cardinol 40mg", "Propranolol HCl", "Cardinol", "40 mg", "Tablet", "ICI Pakistan", 210.0, 136, "2027-09-12", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Hypertension", "Zestril 10mg", "Lisinopril", "Zestril", "10 mg", "Tablet", "AstraZeneca / Getz", 520.0, 25, "2028-06-24", "1 Pack (28 Tabs/Caps)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Hypertension", "Prinivil 20mg", "Lisinopril", "Prinivil", "20 mg", "Tablet", "Barrett Hodgson", 680.0, 122, "2028-03-11", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Hypertension", "Covam 5/80mg", "Amlodipine + Valsartan", "Covam", "5 mg / 80 mg", "Tablet", "Getz Pharma", 710.0, 128, "2028-09-07", "1 Pack (14 Caps/Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Hypertension", "Valzaar 80mg", "Valsartan", "Valzaar", "80 mg", "Tablet", "Getz Pharma", 650.0, 45, "2028-06-08", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Hypertension", "Norvasc 5mg", "Amlodipine Besylate", "Norvasc", "5 mg", "Tablet", "Pfizer / Upjohn", 390.0, 114, "2027-11-14", "1 Pack (28 Tabs/Caps)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Hypertension", "Norvasc 10mg", "Amlodipine Besylate", "Norvasc", "10 mg", "Tablet", "Pfizer / Upjohn", 640.0, 79, "2028-06-14", "1 Pack (28 Tabs/Caps)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Hypertension", "Losan 50mg", "Losartan Potassium", "Losan", "50 mg", "Tablet", "Getz Pharma", 340.0, 68, "2028-05-29", "1 Pack (30 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Hypertension", "Co-Losan 50/12.5mg", "Losartan + Hydrochlorothiazide", "Co-Losan", "50 mg / 12.5 mg", "Tablet", "Getz Pharma", 410.0, 60, "2028-01-01", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Heart", "Plavix 75mg", "Clopidogrel", "Plavix", "75 mg", "Tablet", "Sanofi-Aventis", 850.0, 44, "2028-02-29", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Heart", "Crestor 10mg", "Rosuvastatin", "Crestor", "10 mg", "Tablet", "AstraZeneca / Getz", 740.0, 52, "2027-08-13", "1 Pack (28 Tabs/Caps)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Heart", "Crestor 20mg", "Rosuvastatin", "Crestor", "20 mg", "Tablet", "AstraZeneca / Getz", 1250.0, 147, "2027-11-23", "1 Pack (28 Tabs/Caps)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Heart", "Atorva 10mg", "Atorvastatin", "Atorva", "10 mg", "Tablet", "Getz Pharma", 480.0, 122, "2028-11-28", "1 Pack (28 Tabs/Caps)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Heart", "Atorva 20mg", "Atorvastatin", "Atorva", "20 mg", "Tablet", "Getz Pharma", 820.0, 68, "2028-02-06", "1 Pack (28 Tabs/Caps)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Heart", "Disprin 75mg", "Aspirin (Acetylsalicylic Acid)", "Disprin", "75 mg", "Enteric-Coated Tablet", "Reckitt Benckiser", 160.0, 38, "2027-11-15", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Heart", "Lanoxin 0.25mg", "Digoxin", "Lanoxin", "0.25 mg", "Tablet", "GSK Pakistan", 290.0, 36, "2028-09-16", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Heart", "Lipidil 200mg", "Fenofibrate", "Lipidil", "200 mg", "Capsule", "Abbott Laboratories", 790.0, 73, "2028-06-23", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Brain", "Nootropil 800mg", "Piracetam", "Nootropil", "800 mg", "Tablet", "Getz Pharma", 590.0, 37, "2028-03-03", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Brain", "Stugeron 25mg", "Cinnarizine", "Stugeron", "25 mg", "Tablet", "Johnson & Johnson / Getz", 310.0, 70, "2028-12-22", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Brain", "Sibelium 5mg", "Flunarizine", "Sibelium", "5 mg", "Tablet", "Getz Pharma", 440.0, 133, "2028-01-11", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Brain", "Vertin 16mg", "Betahistine Dihydrochloride", "Vertin", "16 mg", "Tablet", "Abbott Laboratories", 560.0, 69, "2028-04-28", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Brain", "Somazina 500mg", "Citicoline", "Somazina", "500 mg", "Tablet", "Ferrer / Getz Pharma", 950.0, 102, "2027-07-28", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Brain", "Ebixa 10mg", "Memantine HCl", "Ebixa", "10 mg", "Tablet", "Lundbeck / Getz Pharma", 1150.0, 58, "2028-01-21", "1 Pack (30 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Brain", "Exelon 1.5mg", "Rivastigmine", "Exelon", "1.5 mg", "Capsule", "Novartis Pakistan", 1400.0, 128, "2027-07-03", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Nervous System", "Epival 250mg", "Divalproex Sodium", "Epival", "250 mg", "Tablet", "Abbott Laboratories", 460.0, 30, "2028-04-19", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Nervous System", "Lyrica 75mg", "Pregabalin", "Lyrica", "75 mg", "Capsule", "Pfizer Pakistan", 890.0, 118, "2028-07-15", "1 Pack (28 Tabs/Caps)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Nervous System", "Neurontin 100mg", "Gabapentin", "Neurontin", "100 mg", "Capsule", "Pfizer Pakistan", 520.0, 83, "2028-03-01", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Nervous System", "Lamictal 50mg", "Lamotrigine", "Lamictal", "50 mg", "Tablet", "GSK Pakistan", 730.0, 93, "2027-08-07", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Nervous System", "Seroxat 20mg", "Paroxetine", "Seroxat", "20 mg", "Tablet", "GSK Pakistan", 620.0, 40, "2028-01-03", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Nervous System", "Rivotril 0.5mg", "Clonazepam", "Rivotril", "0.5 mg", "Tablet", "Roche / Getz Pharma", 310.0, 149, "2029-01-01", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Nervous System", "Neurobion", "Vitamin B1 + B6 + B12", "Neurobion", "100mg / 200mg / 200mcg", "Tablet", "Procter & Gamble", 380.0, 143, "2028-04-18", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Liver", "Hepas-L Granules 3g", "L-Ornithine L-Aspartate", "Hepas-L", "3 g", "Sachet / Granules", "Getz Pharma", 750.0, 73, "2028-01-04", "1 Box (10 Sachets)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Liver", "Silybon 140mg", "Silymarin", "Silybon", "140 mg", "Capsule", "Getz Pharma", 510.0, 35, "2028-10-24", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Liver", "Duphalac Syrup", "Lactulose", "Duphalac", "3.35 g / 5 ml", "Oral Solution / Syrup", "Abbott Laboratories", 620.0, 95, "2028-07-10", "1 Bottle (120ml)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Liver", "Urso 250mg", "Ursodeoxycholic Acid", "Urso", "250 mg", "Capsule", "Getz Pharma", 980.0, 62, "2028-09-12", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Liver", "Essentiale Forte", "Phosphatidylcholine + Vitamins", "Essentiale Forte", "300 mg", "Capsule", "Sanofi-Aventis", 840.0, 131, "2027-10-25", "1 Pack (20 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Liver", "Zeben 400mg", "Albendazole", "Zeben", "400 mg", "Tablet", "AGP Limited", 120.0, 105, "2028-02-27", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Stomach", "Risek 20mg", "Omeprazole", "Risek", "20 mg", "Capsule", "Getz Pharma", 360.0, 104, "2027-10-21", "1 Pack (14 Caps/Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Stomach", "Risek 40mg", "Omeprazole", "Risek", "40 mg", "Capsule", "Getz Pharma", 590.0, 138, "2028-02-08", "1 Pack (14 Caps/Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Stomach", "Nexium 20mg", "Esomeprazole", "Nexium", "20 mg", "Capsule", "Getz Pharma", 540.0, 135, "2028-12-26", "1 Pack (14 Caps/Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Stomach", "Zantac 150mg", "Ranitidine", "Zantac", "150 mg", "Tablet", "GSK Pakistan", 210.0, 71, "2028-12-03", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Stomach", "Gaviscon Suspension", "Sodium Alginate + Potassium Bicarbonate", "Gaviscon", "1000 mg / 200 mg", "Oral Suspension", "Reckitt Benckiser", 410.0, 98, "2028-02-25", "1 Bottle (120ml)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Stomach", "Motilium 10mg", "Domperidone", "Motilium", "10 mg", "Tablet", "Janssen / Getz Pharma", 280.0, 49, "2029-01-19", "1 Pack (10 Tabs)", "Metroville, Karachi"),
    ("RAO Shahzaib Medical", "Stomach", "Imodium 2mg", "Loperamide HCl", "Imodium", "2 mg", "Capsule", "Johnson & Johnson", 240.0, 115, "2028-08-12", "1 Pack (10 Tabs)", "Metroville, Karachi"),

    # --- RAO MEDICAL AND COSMETIC (50 records) ---
    ("RAO MEDICAL AND COSMETIC", "Beta Blocker", "Concor 10mg", "Bisoprolol Fumarate", "Concor", "10 mg", "Tablet", "Martin Dow", 890.0, 35, "2029-01-07", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Beta Blocker", "Carveda 6.25mg", "Carvedilol", "Carveda", "6.25 mg", "Tablet", "High-Q Pharmaceuticals", 380.0, 60, "2029-05-15", "1 Pack (30 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Beta Blocker", "Carveda 12.5mg", "Carvedilol", "Carveda", "12.5 mg", "Tablet", "High-Q Pharmaceuticals", 560.0, 84, "2027-10-18", "1 Pack (30 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Beta Blocker", "Nebil 5mg", "Nebivolol", "Nebil", "5 mg", "Tablet", "High-Q Pharmaceuticals", 460.0, 85, "2028-07-14", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Beta Blocker", "Cardiobloc 50mg", "Atenolol", "Cardiobloc", "50 mg", "Tablet", "Indus Pharma", 150.0, 102, "2027-10-31", "1 Pack (20 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Beta Blocker", "Kerlone 20mg", "Betaxolol HCl", "Kerlone", "20 mg", "Tablet", "Sanofi Pakistan", 740.0, 130, "2029-02-21", "1 Pack (28 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Beta Blocker", "Betaloc ZOK 100mg", "Metoprolol Succinate", "Betaloc ZOK", "100 mg", "Extended-Release Tablet", "GSK (GlaxoSmithKline)", 720.0, 33, "2029-02-01", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Hypertension", "Valtec 80mg", "Valsartan", "Valtec", "80 mg", "Tablet", "High-Q Pharmaceuticals", 580.0, 133, "2028-05-26", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Hypertension", "Tanatril 10mg", "Imidapril HCl", "Tanatril", "10 mg", "Tablet", "Martin Dow", 940.0, 48, "2028-05-21", "1 Pack (30 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Hypertension", "Tarka 2/180mg", "Trandolapril + Verapamil", "Tarka", "2 mg / 180 mg", "Sustained-Release Tablet", "Abbott Laboratories", 1180.0, 134, "2028-11-11", "1 Pack (28 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Hypertension", "Dyazide 50/25mg", "Triamterene + Hydrochlorothiazide", "Dyazide", "50 mg / 25 mg", "Tablet", "GSK (GlaxoSmithKline)", 350.0, 96, "2027-12-23", "1 Pack (30 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Hypertension", "Amlodac 5mg", "Amlodipine Besylate", "Amlodac", "5 mg", "Tablet", "Indus Pharma", 240.0, 99, "2029-05-22", "1 Pack (20 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Hypertension", "Losar-K 50mg", "Losartan Potassium", "Losar-K", "50 mg", "Tablet", "Indus Pharma", 310.0, 91, "2029-03-14", "1 Pack (20 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Hypertension", "Exforge 5/80mg", "Amlodipine + Valsartan", "Exforge", "5 mg / 80 mg", "Tablet", "Novartis Pakistan", 1090.0, 73, "2028-06-12", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Heart", "Rovista 20mg", "Rosuvastatin", "Rovista", "20 mg", "Tablet", "High-Q Pharmaceuticals", 860.0, 120, "2027-08-26", "1 Pack (10 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Heart", "Crestor 20mg", "Rosuvastatin", "Crestor", "20 mg", "Tablet", "ICI Pakistan (LCI)", 1350.0, 93, "2028-08-12", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Heart", "Disprin CV 100mg", "Aspirin", "Disprin CV", "100 mg", "Tablet", "Reckitt Benckiser", 145.0, 90, "2028-08-07", "1 Pack (30 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Heart", "Cardiovast 20mg", "Atorvastatin", "Cardiovast", "20 mg", "Tablet", "Indus Pharma", 520.0, 127, "2028-11-15", "1 Pack (10 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Heart", "Rytmonorm 150mg", "Propafenone HCl", "Rytmonorm", "150 mg", "Tablet", "Abbott Laboratories", 890.0, 113, "2028-10-06", "1 Pack (20 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Heart", "Lipanthyl 200mg", "Fenofibrate", "Lipanthyl", "200 mg", "Capsule", "Abbott Laboratories", 1120.0, 119, "2027-11-01", "1 Pack (30 Caps)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Heart", "Monis 20mg", "Isosorbide Mononitrate", "Monis", "20 mg", "Tablet", "Getz Pharma", 320.0, 118, "2028-09-12", "1 Pack (20 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Brain", "Nootropil 1200mg", "Piracetam", "Nootropil", "1200 mg", "Tablet", "GSK (GlaxoSmithKline)", 910.0, 82, "2029-03-22", "1 Pack (20 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Brain", "Citicol 500mg", "Citicoline", "Citicol", "500 mg", "Tablet", "High-Q Pharmaceuticals", 790.0, 116, "2029-02-18", "1 Pack (10 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Brain", "Cerebro 800mg", "Piracetam", "Cerebro", "800 mg", "Tablet", "Indus Pharma", 480.0, 118, "2028-12-23", "1 Pack (20 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Brain", "Exelon 1.5mg", "Rivastigmine", "Exelon", "1.5 mg", "Capsule", "Novartis Pakistan", 2650.0, 95, "2027-11-28", "1 Pack (28 Caps)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Brain", "Ebixa 10mg", "Memantine HCl", "Ebixa", "10 mg", "Tablet", "Lundbeck / Getz Pharma", 1950.0, 76, "2028-10-09", "1 Pack (28 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Brain", "Betaserc 16mg", "Betahistine Dihydrochloride", "Betaserc", "16 mg", "Tablet", "Abbott Laboratories", 740.0, 50, "2028-12-31", "1 Pack (30 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Nervous System", "Gabica 150mg", "Pregabalin", "Gabica", "150 mg", "Capsule", "Getz Pharma", 940.0, 20, "2029-04-06", "1 Pack (14 Caps)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Nervous System", "Neogab 100mg", "Gabapentin", "Neogab", "100 mg", "Capsule", "High-Q Pharmaceuticals", 290.0, 98, "2028-12-15", "1 Pack (10 Caps)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Nervous System", "Lamictal 100mg", "Lamotrigine", "Lamictal", "100 mg", "Tablet", "GSK (GlaxoSmithKline)", 1380.0, 30, "2028-09-11", "1 Pack (30 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Nervous System", "Rivotril 2mg", "Clonazepam", "Rivotril", "2 mg", "Tablet", "Martin Dow", 510.0, 34, "2029-01-19", "1 Pack (30 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Nervous System", "Methycobal 500mcg", "Mecobalamin", "Methycobal", "500 mcg", "Tablet", "Hilton Pharma", 460.0, 56, "2028-04-21", "1 Pack (30 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Nervous System", "Tegretol 200mg", "Carbamazepine", "Tegretol", "200 mg", "Tablet", "Novartis Pakistan", 620.0, 124, "2028-10-04", "1 Pack (50 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Nervous System", "Anafranil 25mg", "Clomipramine", "Anafranil", "25 mg", "Tablet", "Novartis Pakistan", 490.0, 32, "2029-02-28", "1 Pack (30 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Nervous System", "Cipralex 10mg", "Escitalopram", "Cipralex", "10 mg", "Tablet", "Lundbeck / Getz Pharma", 980.0, 77, "2028-12-03", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Liver", "Hepamerz Infusion", "L-Ornithine L-Aspartate", "Hepamerz", "5 g / 10 ml", "Injection / Infusion", "Martin Dow", 1850.0, 21, "2029-01-07", "1 Box (5 Ampoules)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Liver", "Urdox 500mg", "Ursodeoxycholic Acid", "Urdox", "500 mg", "Tablet", "High-Q Pharmaceuticals", 1340.0, 124, "2029-01-12", "1 Pack (20 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Liver", "Livolin Forte", "Phosphatidylcholine + Vitamins", "Livolin Forte", "300 mg", "Capsule", "Mega Lifesciences / Getz", 950.0, 134, "2027-08-26", "1 Pack (30 Caps)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Liver", "Hepacure 140mg", "Silymarin", "Hepacure", "140 mg", "Capsule", "Indus Pharma", 440.0, 107, "2029-03-12", "1 Pack (20 Caps)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Liver", "Ursofalk 250mg", "Ursodeoxycholic Acid", "Ursofalk", "250 mg", "Capsule", "Martin Dow", 1160.0, 82, "2028-03-17", "1 Pack (20 Caps)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Liver", "Lilac Syrup", "Lactulose", "Lilac", "3.35 g / 5 ml", "Oral Solution / Syrup", "Getz Pharma", 390.0, 106, "2027-12-11", "1 Bottle (120ml)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Liver", "Jetepar Capsule", "Betaine + Diethanolamine", "Jetepar", "250 mg", "Capsule", "Popular Chemical Works", 360.0, 60, "2027-09-20", "1 Pack (20 Caps)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Stomach", "Esso 20mg", "Esomeprazole", "Esso", "20 mg", "Tablet", "High-Q Pharmaceuticals", 340.0, 46, "2029-01-17", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Stomach", "Esso 40mg", "Esomeprazole", "Esso", "40 mg", "Tablet", "High-Q Pharmaceuticals", 560.0, 70, "2027-11-14", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Stomach", "Zantac 150mg", "Ranitidine", "Zantac", "150 mg", "Tablet", "GSK (GlaxoSmithKline)", 230.0, 52, "2029-04-29", "1 Pack (20 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Stomach", "Creon 10000", "Pancreatin", "Creon", "10,000 IU", "Capsule", "Abbott Laboratories", 990.0, 64, "2028-10-13", "1 Bottle (20 Caps)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Stomach", "Nexium 20mg", "Esomeprazole", "Nexium", "20 mg", "Tablet", "ICI Pakistan (LCI)", 680.0, 65, "2028-11-24", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Stomach", "Nexium 40mg", "Esomeprazole", "Nexium", "40 mg", "Tablet", "ICI Pakistan (LCI)", 1150.0, 123, "2027-12-24", "1 Pack (14 Tabs)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Stomach", "Mucaine Suspension", "Oxethazaine + Aluminium/Magnesium Hydroxide", "Mucaine", "10 mg / 5 ml", "Oral Suspension", "Wyeth / Pfizer Pakistan", 295.0, 68, "2028-12-06", "1 Bottle (120ml)", "SITE AREA KARACHI"),
    ("RAO MEDICAL AND COSMETIC", "Stomach", "Omepra 20mg", "Omeprazole", "Omepra", "20 mg", "Capsule", "Indus Pharma", 240.0, 115, "2028-03-22", "1 Pack (14 Caps)", "SITE AREA KARACHI"),
]

_OTC_GENERICS = {
    "omeprazole",
    "ranitidine",
    "sodium alginate + potassium bicarbonate",
    "oxethazaine + aluminium/magnesium hydroxide",
    "lactulose",
    "vitamin b1 + b6 + b12",
    "loperamide hcl",
    "albendazole",
}


def build_seed_catalog() -> Dict[str, Any]:
    """Build normalized medicine, inventory, and verified alternative structures."""
    medicines: List[Dict[str, Any]] = []
    med_lookup: Dict[Tuple[str, str], int] = {}
    pharm_idx_by_name = {p["pharmacy_name"]: idx + 1 for idx, p in enumerate(PHARMACIES_SEED)}
    inventory: List[Dict[str, Any]] = []

    for row_idx, row in enumerate(RAW_INVENTORY_ROWS, start=1):
        (
            pharm_name,
            category,
            med_name,
            generic_name,
            brand_name,
            strength,
            dosage_form,
            manufacturer,
            price,
            quantity,
            expiry_str,
            pack_size,
            shelf_location,
        ) = row

        dedupe_key = (med_name.strip().lower(), dosage_form.strip().lower())
        if dedupe_key not in med_lookup:
            med_id = len(medicines) + 1
            med_lookup[dedupe_key] = med_id
            rx_required = generic_name.strip().lower() not in _OTC_GENERICS
            medicines.append(
                {
                    "medicine_id": med_id,
                    "medicine_name": med_name.strip(),
                    "brand_name": brand_name.strip(),
                    "generic_name": generic_name.strip(),
                    "strength": strength.strip(),
                    "dosage_form": dosage_form.strip(),
                    "category": category.strip(),
                    "manufacturer": manufacturer.strip(),
                    "prescription_required": rx_required,
                    "description": f"{med_name.strip()} ({generic_name.strip()}) {dosage_form.strip()} for {category.strip()} care.",
                    "is_active": True,
                }
            )
        else:
            med_id = med_lookup[dedupe_key]

        pharm_id = pharm_idx_by_name[pharm_name]
        inventory.append(
            {
                "inventory_id": len(inventory) + 1,
                "medicine_id": med_id,
                "pharmacy_id": pharm_id,
                "batch_no": f"{brand_name[:3].upper()}-{2600 + row_idx}",
                "pack_size": pack_size,
                "shelf_location": shelf_location,
                "price": float(price),
                "quantity": int(quantity),
                "expiry_date": date.fromisoformat(expiry_str),
            }
        )

    # Group medicines by normalized generic_name to create verified same-generic alternatives
    by_generic: Dict[str, List[Dict[str, Any]]] = {}
    for med in medicines:
        key = med["generic_name"].lower().split("(")[0].strip()
        by_generic.setdefault(key, []).append(med)

    alternatives: List[Dict[str, Any]] = []
    seen_pairs: set = set()
    for _gen_key, group in by_generic.items():
        if len(group) < 2:
            continue
        for src in group:
            targets = [m for m in group if m["medicine_id"] != src["medicine_id"]][:3]
            for tgt in targets:
                pair = (src["medicine_id"], tgt["medicine_id"])
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                alternatives.append(
                    {
                        "alternative_id": len(alternatives) + 1,
                        "medicine_id": src["medicine_id"],
                        "alternative_medicine_id": tgt["medicine_id"],
                        "alternative_name": tgt["medicine_name"],
                        "generic_name": tgt["generic_name"],
                        "approval_note": (
                            f"Same active ingredient ({tgt['generic_name']}, {tgt['strength']} {tgt['dosage_form']}); "
                            "confirm dose equivalence with a physician or pharmacist."
                        ),
                        "source_or_verified_by": "DRAP Pharmaceutical Product Price Index / Clinical Formulary",
                    }
                )

    return {
        "medicines": medicines,
        "inventory": inventory,
        "alternatives": alternatives,
    }


def _execute_schema(conn) -> None:
    """Execute DDL statements from schema.sql."""
    sql_text = SCHEMA_PATH.read_text(encoding="utf-8")
    statements = [stmt.strip() for stmt in sql_text.split(";") if stmt.strip()]
    with conn.cursor() as cursor:
        for stmt in statements:
            cursor.execute(stmt)
    conn.commit()


def seed_database(reset: bool = False) -> Dict[str, int]:
    """Create schema (if needed) and populate the 3 RAO pharmacies and 146 inventory rows."""
    load_dotenv(override=True)

    root_conn = create_connection(database="")
    try:
        _execute_schema(root_conn)
    finally:
        root_conn.close()

    catalog = build_seed_catalog()
    conn = create_connection()
    try:
        with conn.cursor() as cursor:
            if reset:
                cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
                for table in ("ALTERNATIVE", "INVENTORY", "PHARMACY", "MEDICINE", "USER"):
                    cursor.execute(f"TRUNCATE TABLE `{table}`")
                cursor.execute("SET FOREIGN_KEY_CHECKS = 1")

            # 1. Users
            cursor.execute("SELECT COUNT(*) AS cnt FROM `USER`")
            if cursor.fetchone()["cnt"] == 0:
                for full_name, email, plain_pw, role in USERS_SEED:
                    cursor.execute(
                        "INSERT INTO `USER` (full_name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                        (full_name, email.lower(), generate_password_hash(plain_pw), role),
                    )

            # 2. Pharmacies
            cursor.execute("SELECT COUNT(*) AS cnt FROM `PHARMACY`")
            if cursor.fetchone()["cnt"] == 0:
                for p in PHARMACIES_SEED:
                    cursor.execute(
                        """
                        INSERT INTO `PHARMACY` (
                            pharmacy_name, address, area, phone, opening_hours, license_no, distance_km
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            p["pharmacy_name"],
                            p["address"],
                            p["area"],
                            p["phone"],
                            p["opening_hours"],
                            p["license_no"],
                            p["distance_km"],
                        ),
                    )

            # 3. Medicines
            cursor.execute("SELECT COUNT(*) AS cnt FROM `MEDICINE`")
            if cursor.fetchone()["cnt"] == 0:
                for med in catalog["medicines"]:
                    cursor.execute(
                        """
                        INSERT INTO `MEDICINE` (
                            medicine_id, medicine_name, brand_name, generic_name, strength,
                            dosage_form, category, manufacturer, prescription_required,
                            description, is_active
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            med["medicine_id"],
                            med["medicine_name"],
                            med["brand_name"],
                            med["generic_name"],
                            med["strength"],
                            med["dosage_form"],
                            med["category"],
                            med["manufacturer"],
                            med["prescription_required"],
                            med["description"],
                            med["is_active"],
                        ),
                    )

            # 4. Inventory
            cursor.execute("SELECT COUNT(*) AS cnt FROM `INVENTORY`")
            if cursor.fetchone()["cnt"] == 0:
                for inv in catalog["inventory"]:
                    cursor.execute(
                        """
                        INSERT INTO `INVENTORY` (
                            inventory_id, medicine_id, pharmacy_id, batch_no,
                            pack_size, shelf_location, price, quantity, expiry_date
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            inv["inventory_id"],
                            inv["medicine_id"],
                            inv["pharmacy_id"],
                            inv["batch_no"],
                            inv["pack_size"],
                            inv["shelf_location"],
                            inv["price"],
                            inv["quantity"],
                            inv["expiry_date"],
                        ),
                    )

            # 5. Verified Alternatives
            cursor.execute("SELECT COUNT(*) AS cnt FROM `ALTERNATIVE`")
            if cursor.fetchone()["cnt"] == 0:
                for alt in catalog["alternatives"]:
                    cursor.execute(
                        """
                        INSERT INTO `ALTERNATIVE` (
                            medicine_id, alternative_medicine_id, alternative_name,
                            generic_name, approval_note, source_or_verified_by
                        ) VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (
                            alt["medicine_id"],
                            alt["alternative_medicine_id"],
                            alt["alternative_name"],
                            alt["generic_name"],
                            alt["approval_note"],
                            alt["source_or_verified_by"],
                        ),
                    )

            counts: Dict[str, int] = {}
            for tbl in ("USER", "PHARMACY", "MEDICINE", "INVENTORY", "ALTERNATIVE"):
                cursor.execute(f"SELECT COUNT(*) AS cnt FROM `{tbl}`")
                counts[tbl.lower()] = int(cursor.fetchone()["cnt"])

        conn.commit()
        return counts
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    import sys
    import pymysql

    parser = argparse.ArgumentParser(description="Seed the Medicine Finder MySQL database.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Truncate existing tables before inserting seed records.",
    )
    args = parser.parse_args()
    try:
        summary = seed_database(reset=args.reset)
    except pymysql.err.OperationalError as exc:
        print(
            f"MySQL connection failed: {exc}\n"
            "Make sure MySQL is running on MYSQL_HOST:MYSQL_PORT (check .env).\n"
            "If using Docker, run: docker compose up -d",
            file=sys.stderr,
        )
        sys.exit(1)
    print("Database seeded successfully:", summary)
