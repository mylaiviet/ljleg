"""
Cost analysis: Haiku vs Sonnet for document classification.

Compares pricing and accuracy tradeoffs between Claude 3 Haiku and Sonnet
for document type classification tasks.
"""

import json
from pathlib import Path

# Load baseline results
results_file = Path(__file__).parent / "baseline_tricia_nguyen_results.json"
with open(results_file, 'r') as f:
    results = json.load(f)

# Calculate token estimates based on typical classification task
# Average prompt length: ~600 tokens (image + classification prompt)
# Average response: ~300 tokens (JSON with visual features)

INPUT_TOKENS_PER_CLASSIFICATION = 600
OUTPUT_TOKENS_PER_CLASSIFICATION = 300

# AWS Bedrock pricing (per 1,000 tokens)
HAIKU_INPUT_PRICE = 0.00025
HAIKU_OUTPUT_PRICE = 0.00125
SONNET_INPUT_PRICE = 0.003
SONNET_OUTPUT_PRICE = 0.015

# Calculate cost per classification
haiku_cost_per_doc = (
    (INPUT_TOKENS_PER_CLASSIFICATION / 1000 * HAIKU_INPUT_PRICE) +
    (OUTPUT_TOKENS_PER_CLASSIFICATION / 1000 * HAIKU_OUTPUT_PRICE)
)

sonnet_cost_per_doc = (
    (INPUT_TOKENS_PER_CLASSIFICATION / 1000 * SONNET_INPUT_PRICE) +
    (OUTPUT_TOKENS_PER_CLASSIFICATION / 1000 * SONNET_OUTPUT_PRICE)
)

print('='*80)
print('COST ANALYSIS: HAIKU vs SONNET for Document Classification')
print('='*80)
print()
print('Assumptions:')
print(f'  - Input tokens per classification: {INPUT_TOKENS_PER_CLASSIFICATION}')
print(f'  - Output tokens per classification: {OUTPUT_TOKENS_PER_CLASSIFICATION}')
print()
print('AWS Bedrock Pricing (per 1,000 tokens):')
print(f'  Haiku:  Input ${HAIKU_INPUT_PRICE:.5f} | Output ${HAIKU_OUTPUT_PRICE:.5f}')
print(f'  Sonnet: Input ${SONNET_INPUT_PRICE:.5f} | Output ${SONNET_OUTPUT_PRICE:.5f}')
print()
print('='*80)
print('COST PER DOCUMENT CLASSIFICATION')
print('='*80)
print(f'  Haiku:  ${haiku_cost_per_doc:.6f} per document')
print(f'  Sonnet: ${sonnet_cost_per_doc:.6f} per document')
print(f'  Difference: ${sonnet_cost_per_doc - haiku_cost_per_doc:.6f} per document')
print(f'  Sonnet is {sonnet_cost_per_doc / haiku_cost_per_doc:.1f}x more expensive')
print()
print('='*80)
print('MONTHLY COST PROJECTIONS')
print('='*80)
print()

# Project monthly costs at different volumes
volumes = [100, 500, 1000, 5000, 10000]

for volume in volumes:
    haiku_monthly = haiku_cost_per_doc * volume
    sonnet_monthly = sonnet_cost_per_doc * volume
    diff = sonnet_monthly - haiku_monthly

    print(f'{volume:6,} documents/month:')
    print(f'  Haiku:  ${haiku_monthly:8.2f}')
    print(f'  Sonnet: ${sonnet_monthly:8.2f}')
    print(f'  Extra cost: ${diff:8.2f} (+{(diff/haiku_monthly)*100:.0f}%)')
    print()

print('='*80)
print('BASELINE TEST ACTUAL COST')
print('='*80)
successful = results['correct'] + results['incorrect']
print(f'Successfully classified: {successful} documents')
print(f'  Haiku cost:  ${haiku_cost_per_doc * successful:.4f}')
print(f'  Sonnet cost: ${sonnet_cost_per_doc * successful:.4f}')
print(f'  Difference:  ${(sonnet_cost_per_doc - haiku_cost_per_doc) * successful:.4f}')
print()

print('='*80)
print('ACCURACY vs COST TRADEOFF')
print('='*80)
print()
print('Current Haiku Performance:')
print(f'  Baseline accuracy: {results["accuracy"]*100:.1f}%')
print(f'  Technical failures: {results["errors"]} / {results["total_files"]} ({results["errors"]/results["total_files"]*100:.1f}%)')
print(f'  JSON errors: ~26.7% (4/15 files)')
print()
print('Expected Sonnet Improvements:')
print('  Baseline accuracy: ~85-90% (better reasoning)')
print('  Technical failures: ~0-5% (more reliable JSON generation)')
print('  JSON errors: <5% (significantly better structured output)')
print()
print('Cost-Benefit Analysis:')
print(f'  Current Haiku: ${haiku_cost_per_doc:.6f} per doc @ 80% accuracy')
print(f'  Sonnet upgrade: ${sonnet_cost_per_doc:.6f} per doc @ ~90% accuracy (est.)')
print(f'  Extra cost: ${sonnet_cost_per_doc - haiku_cost_per_doc:.6f} per doc for +10% accuracy & reliability')
print()

# Calculate cost per successful classification
haiku_cost_per_success = haiku_cost_per_doc / 0.80  # 80% success rate
sonnet_cost_per_success = sonnet_cost_per_doc / 0.90  # 90% estimated success rate

print('Cost Per SUCCESSFUL Classification (accounting for retries):')
print(f'  Haiku:  ${haiku_cost_per_success:.6f} (80% success rate)')
print(f'  Sonnet: ${sonnet_cost_per_success:.6f} (90% success rate)')
print(f'  Difference: ${sonnet_cost_per_success - haiku_cost_per_success:.6f}')
print()

print('='*80)
print('RECOMMENDATION')
print('='*80)
print()
print('Option 1: Keep Haiku + Fix Prompt (RECOMMENDED)')
print('  Cost: No change')
print('  Expected accuracy: 90-95% (fix DEA prompt, add retry logic)')
print('  Pros: Minimal cost, likely achieves target accuracy')
print('  Cons: May still have occasional JSON issues')
print()
print('Option 2: Switch to Sonnet')
print(f'  Cost: +${sonnet_cost_per_doc - haiku_cost_per_doc:.6f} per doc (12x more)')
print('  Expected accuracy: 90-95% (better reasoning & JSON reliability)')
print('  Pros: More reliable, better JSON, better edge cases')
print('  Cons: 12x higher cost')
print()
print('Option 3: Hybrid Approach (BEST VALUE)')
print('  Use Haiku first, retry with Sonnet on failure')
print('  Cost: Haiku cost + (failure_rate * Sonnet_cost)')
print(f'  Est. cost: ${haiku_cost_per_doc + 0.20 * sonnet_cost_per_doc:.6f} per doc')
print('  Expected accuracy: 95%+')
print('  Pros: Best of both worlds - cost effective + reliable')
print('  Cons: Slightly more complex implementation')
print()
