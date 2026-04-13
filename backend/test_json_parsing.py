"""
Test script to demonstrate robust JSON parsing fallback strategies.

Run from backend directory:
    python test_json_parsing.py
"""

import json
import re
from typing import Any


def safe_json_parse(content: str, log_func=None) -> dict[str, Any]:
    """
    Safely parse JSON with multiple fallback strategies.
    """
    if not content or not content.strip():
        raise ValueError("Empty response from LLM")
    
    log_func = log_func or print
    content = content.strip()
    
    # Strategy 1: Direct parse
    try:
        result = json.loads(content)
        log_func("✓ Strategy 1: Direct parsing succeeded")
        return result
    except json.JSONDecodeError as e:
        log_func(f"✗ Strategy 1 failed: {str(e)[:80]}")
    
    # Strategy 2: Remove trailing commas
    try:
        content_fixed = re.sub(r',(\s*[}\]])', r'\1', content)
        result = json.loads(content_fixed)
        log_func("✓ Strategy 2: Fixed trailing commas")
        return result
    except json.JSONDecodeError as e:
        log_func(f"✗ Strategy 2 failed: {str(e)[:80]}")
    
    # Strategy 3: Unwrap markdown
    try:
        match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', content)
        if match:
            content_unwrapped = match.group(1)
            result = json.loads(content_unwrapped)
            log_func("✓ Strategy 3: Removed markdown code block")
            return result
    except json.JSONDecodeError as e:
        log_func(f"✗ Strategy 3 failed: {str(e)[:80]}")
    
    # Strategy 4: Extract JSON using regex
    try:
        match = re.search(r'\{[\s\S]*\}', content)
        if match:
            content_extracted = match.group(0)
            content_extracted = re.sub(r',(\s*[}\]])', r'\1', content_extracted)
            result = json.loads(content_extracted)
            log_func("✓ Strategy 4: Extracted JSON with regex")
            return result
    except json.JSONDecodeError as e:
        log_func(f"✗ Strategy 4 failed: {str(e)[:80]}")
    
    # Strategy 5: Character-by-character recovery
    try:
        chars = []
        depth = 0
        in_string = False
        escape_next = False
        
        for char in content:
            if escape_next:
                chars.append(char)
                escape_next = False
                continue
            
            if char == '\\' and in_string:
                chars.append(char)
                escape_next = True
                continue
            
            if char == '"':
                in_string = not in_string
                chars.append(char)
            elif char == '{':
                depth += 1
                chars.append(char)
            elif char == '}':
                depth = max(0, depth - 1)
                chars.append(char)
                if depth == 0:
                    break
            else:
                chars.append(char)
        
        if depth > 0:
            chars.append('}' * depth)
        
        content_recovered = ''.join(chars)
        content_recovered = re.sub(r',(\s*[}\]])', r'\1', content_recovered)
        
        result = json.loads(content_recovered)
        log_func("✓ Strategy 5: Character-by-character recovery")
        return result
    except json.JSONDecodeError as e:
        log_func(f"✗ Strategy 5 failed: {str(e)[:80]}")
    
    log_func(f"✗ ALL 5 STRATEGIES FAILED. Preview: {content[:100]}")
    raise ValueError(f"JSON parsing failed after 5 strategies. Preview: {content[:100]}")


# Test cases
TEST_CASES = [
    # Test 1: Valid JSON (should succeed immediately)
    {
        "name": "Valid JSON",
        "input": '{"document_type": "invoice", "entities": {}, "summary": {"short": "test", "detailed": "test"}, "highlights": [], "anomalies": [], "confidence_score": 0.9}',
        "should_succeed": True
    },
    
    # Test 2: Trailing commas
    {
        "name": "Trailing Commas",
        "input": '{"document_type": "invoice", "entities": {},}',
        "should_succeed": True
    },
    
    # Test 3: Markdown code block wrapper
    {
        "name": "Markdown Code Block",
        "input": '```json\n{"document_type": "invoice", "entities": {}}\n```',
        "should_succeed": True
    },
    
    # Test 4: Preamble text before JSON
    {
        "name": "Preamble Text",
        "input": 'Here is the extracted JSON:\n{"document_type": "invoice", "entities": {}}',
        "should_succeed": True
    },
    
    # Test 5: Truncated/incomplete JSON
    {
        "name": "Truncated Response",
        "input": '{"document_type": "invoice", "entities": {"Name": ["John D',
        "should_succeed": True
    },
    
    # Test 6: Multiple trailing commas
    {
        "name": "Multiple Trailing Commas",
        "input": '{"type": "test",, "val": 123,}',
        "should_succeed": True
    },
    
    # Test 7: Markdown + trailing comma
    {
        "name": "Markdown + Trailing Comma",
        "input": '```json\n{"type": "test", "val": 123,}\n```',
        "should_succeed": True
    },
    
    # Test 8: Completely invalid (should fail)
    {
        "name": "Completely Invalid",
        "input": 'This is not JSON at all',
        "should_succeed": False
    },
]


def run_tests():
    print("=" * 80)
    print("JSON PARSING ROBUSTNESS TEST SUITE")
    print("=" * 80)
    print()
    
    passed = 0
    failed = 0
    
    for i, test_case in enumerate(TEST_CASES, 1):
        print(f"\nTest {i}: {test_case['name']}")
        print("-" * 80)
        print(f"Input: {test_case['input'][:100]}{'...' if len(test_case['input']) > 100 else ''}")
        print()
        
        try:
            result = safe_json_parse(test_case['input'])
            if test_case['should_succeed']:
                print(f"✓ PASSED - Successfully parsed")
                print(f"  Result keys: {list(result.keys())}")
                passed += 1
            else:
                print(f"✗ FAILED - Should have failed but succeeded")
                failed += 1
        except ValueError as e:
            if not test_case['should_succeed']:
                print(f"✓ PASSED - Failed as expected")
                print(f"  Reason: {str(e)[:100]}")
                passed += 1
            else:
                print(f"✗ FAILED - Should have succeeded but failed")
                print(f"  Error: {str(e)}")
                failed += 1
        except Exception as e:
            print(f"✗ FAILED - Unexpected error type: {type(e).__name__}")
            print(f"  Error: {str(e)}")
            failed += 1
    
    print()
    print("=" * 80)
    print(f"RESULTS: {passed} passed, {failed} failed out of {len(TEST_CASES)} tests")
    print("=" * 80)
    
    return failed == 0


if __name__ == "__main__":
    import sys
    success = run_tests()
    sys.exit(0 if success else 1)
