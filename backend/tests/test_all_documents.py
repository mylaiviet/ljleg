"""
Test document parser with all real credential documents.

This script parses all documents in .test_files folder to help refine the extraction prompt.
"""

import sys
from pathlib import Path
import time
import json

sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

from app.services.document_parser import DocumentParserService

# Test files directory
test_files_dir = Path(r'C:\Users\mylai\OneDrive - Delightful Healthcare\CredentialMate\.test_files')

# Get all PDF and image files
test_files = []
for ext in ['*.pdf', '*.png', '*.jpg', '*.jpeg']:
    test_files.extend(test_files_dir.glob(ext))

print("=" * 100)
print("COMPREHENSIVE DOCUMENT PARSING TEST")
print("=" * 100)
print(f"Test files directory: {test_files_dir}")
print(f"Total files found: {len(test_files)}")
print()

# Initialize parser
parser = DocumentParserService(use_mock=False)
print(f"Parser: Bedrock={'AVAILABLE' if parser.bedrock_runtime else 'NOT AVAILABLE'}, Mock={parser.use_mock}")
print()

# Results storage
results = []
total_time = 0

for i, file_path in enumerate(sorted(test_files), 1):
    print("=" * 100)
    print(f"[{i}/{len(test_files)}] {file_path.name}")
    print("=" * 100)

    # Read file
    with open(file_path, 'rb') as f:
        file_content = f.read()

    print(f"Size: {len(file_content):,} bytes")

    # Determine document type from filename
    filename_lower = file_path.name.lower()
    if 'dea' in filename_lower:
        doc_type = 'DEA'
    elif 'license' in filename_lower or 'missouri' in filename_lower:
        doc_type = 'Medical License'
    elif 'cme' in filename_lower or 'continuing medical' in filename_lower or 'certificate' in filename_lower:
        doc_type = 'CME'
    elif 'board' in filename_lower or 'abim' in filename_lower or 'fellowship' in filename_lower:
        doc_type = 'Board Certification'
    elif 'residency' in filename_lower or 'internship' in filename_lower or 'medical school' in filename_lower:
        doc_type = 'Training Certificate'
    elif 'drivers' in filename_lower or 'photo' in filename_lower:
        doc_type = 'Non-Medical (Skip)'
        print(f"Inferred type: {doc_type}")
        print("SKIPPED - Not a medical credential")
        print()
        continue
    else:
        doc_type = 'Unknown'

    print(f"Inferred type: {doc_type}")

    # Parse (try as CME for now - we only have CME parser implemented)
    start_time = time.time()
    try:
        # For now, test with CME parser (we can add other parsers later)
        result = parser.parse_cme_certificate(file_content, file_path.name)
        elapsed = time.time() - start_time
        total_time += elapsed

        if result.success:
            cme = result.cme_data
            print(f"Status: SUCCESS ({elapsed:.1f}s)")
            print(f"Title: {cme.title}")
            print(f"Provider: {cme.provider}")
            print(f"Credits: {cme.credits}")
            print(f"Completion Date: {cme.completion_date}")
            print(f"Activity Type: {cme.activity_type}")
            print(f"Confidence: {cme.confidence_score:.0%}")

            if cme.metadata and 'reasoning' in cme.metadata:
                print(f"Reasoning: {cme.metadata['reasoning'][:100]}...")

            # Store result
            results.append({
                'file': file_path.name,
                'inferred_type': doc_type,
                'status': 'SUCCESS',
                'title': cme.title,
                'provider': cme.provider,
                'credits': cme.credits,
                'completion_date': str(cme.completion_date) if cme.completion_date else None,
                'activity_type': cme.activity_type,
                'confidence': cme.confidence_score,
                'time': elapsed
            })
        else:
            print(f"Status: FAILED ({elapsed:.1f}s)")
            print(f"Error: {result.error}")

            results.append({
                'file': file_path.name,
                'inferred_type': doc_type,
                'status': 'FAILED',
                'error': result.error,
                'time': elapsed
            })

    except Exception as e:
        elapsed = time.time() - start_time
        total_time += elapsed
        print(f"Status: ERROR ({elapsed:.1f}s)")
        print(f"Error: {str(e)[:200]}")

        results.append({
            'file': file_path.name,
            'inferred_type': doc_type,
            'status': 'ERROR',
            'error': str(e)[:200],
            'time': elapsed
        })

    print()

# Summary
print("=" * 100)
print("SUMMARY")
print("=" * 100)
print(f"Total files tested: {len(results)}")
print(f"Total processing time: {total_time:.1f}s")
print(f"Average time per document: {total_time/len(results) if results else 0:.1f}s")
print()

success_count = sum(1 for r in results if r['status'] == 'SUCCESS')
failed_count = sum(1 for r in results if r['status'] == 'FAILED')
error_count = sum(1 for r in results if r['status'] == 'ERROR')

print(f"SUCCESS: {success_count}/{len(results)} ({success_count/len(results)*100:.0f}%)")
print(f"FAILED:  {failed_count}/{len(results)} ({failed_count/len(results)*100:.0f}%)")
print(f"ERROR:   {error_count}/{len(results)} ({error_count/len(results)*100:.0f}%)")
print()

# Success rate by document type
print("Success rate by document type:")
doc_types = set(r['inferred_type'] for r in results)
for dt in sorted(doc_types):
    dt_results = [r for r in results if r['inferred_type'] == dt]
    dt_success = sum(1 for r in dt_results if r['status'] == 'SUCCESS')
    print(f"  {dt:25s}: {dt_success}/{len(dt_results)} ({dt_success/len(dt_results)*100:.0f}%)")

print()
print("=" * 100)
print("DETAILED RESULTS")
print("=" * 100)

for result in results:
    print(f"\n{result['file']}")
    print(f"  Type: {result['inferred_type']}")
    print(f"  Status: {result['status']}")
    print(f"  Time: {result['time']:.1f}s")

    if result['status'] == 'SUCCESS':
        print(f"  Title: {result['title']}")
        print(f"  Confidence: {result['confidence']:.0%}")
    elif 'error' in result:
        print(f"  Error: {result['error'][:100]}")

print()
print("=" * 100)

# Save results to JSON
output_file = test_files_dir.parent / 'test_results.json'
with open(output_file, 'w') as f:
    json.dump(results, f, indent=2)

print(f"Full results saved to: {output_file}")
