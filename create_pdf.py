import pymupdf
import os

os.makedirs("test_evidence", exist_ok=True)

doc = pymupdf.open()
page = doc.new_page()

text = """
NORTHBRIDGE TECHNICAL COLLEGE
DIGITAL FORENSIC TEST DOCUMENT

CASE ID: NBTC-LAP-017
DOCUMENT: DEVICE INVENTORY REPORT
DATE: 14 DECEMBER 2026

SECTION 1: DEVICE DETAILS

Asset Tag: NBTC-LAP-017
Device Type: Laptop
Colour: Silver
Assigned Location: Innovation Block - Lab 204
Device Status: Reported Missing

SECTION 2: INVENTORY RECORD

The inventory register identifies NBTC-LAP-017
as a laptop assigned to Lab 204.

The inventory record confirms the asset tag
and assigned location.

SECTION 3: INVESTIGATION LIMITATIONS

This document does not identify who handled
or removed the laptop.

No conclusion about responsibility can be
drawn from this inventory record alone.

This is fictional evidence created exclusively
for testing ForensicQuery AI.
"""

page.insert_textbox(
    pymupdf.Rect(50, 50, 550, 780),
    text,
    fontsize=12,
    lineheight=1.5
)

doc.save("test_evidence/device_inventory.pdf")
doc.close()

print("SUCCESS: PDF evidence created!")
