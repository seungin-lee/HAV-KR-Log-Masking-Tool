#!/usr/bin/env python3
"""
Test script for flattening masking feature
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from logic.masking_logic import MaskingLogic


def test_flattening_masking():
    """Test flattening masking with various examples"""
    
    print("=" * 80)
    print("Testing Flattening Masking Feature")
    print("=" * 80)
    
    # Test cases with flattening enabled
    test_cases = [
        {
            'name': 'Simple flattened path',
            'input': 'tb_dut_a_b_c.d.e',
            'expected': 'tb_dut<FLATTENING>.*.e'
        },
        {
            'name': 'Flattened with longer path',
            'input': 'tb_dut_module1_module2.submodule.signal',
            'expected': 'tb_dut<FLATTENING>.*.signal'
        },
        {
            'name': 'Flattened with bit range',
            'input': 'tb_dut_a_b.c.data[7:0]',
            'expected': 'tb_dut<FLATTENING>.*.data[7:0]'
        },
        {
            'name': 'Normal path (no flattening)',
            'input': 'tb_dut.a.b.c',
            'expected': 'tb_dut.*.*.c'
        },
        {
            'name': 'Flattened with multiple middle modules',
            'input': 'tb_dut_x_y_z.m1.m2.m3.signal',
            'expected': 'tb_dut<FLATTENING>.*.*.*.signal'
        }
    ]
    
    # Create MaskingLogic with flattening enabled
    masking = MaskingLogic("tb_dut", [], hierarchy_delimiter='.', mask_flattening=True)
    
    print("\n--- Test with Flattening Enabled ---\n")
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        result = masking.mask_hierarchy_path(test['input'])
        status = "✓ PASS" if result == test['expected'] else "✗ FAIL"
        
        if result == test['expected']:
            passed += 1
        else:
            failed += 1
        
        print(f"{status}: {test['name']}")
        print(f"  Input:    {test['input']}")
        print(f"  Expected: {test['expected']}")
        print(f"  Got:      {result}")
        print()
    
    # Test with flattening disabled (should work normally)
    print("\n--- Test with Flattening Disabled ---\n")
    
    masking_no_flatten = MaskingLogic("tb_dut", [], hierarchy_delimiter='.', mask_flattening=False)
    
    normal_test = {
        'input': 'tb_dut_a_b_c.d.e',
        'expected': 'tb_dut_a_b_c.d.e'  # Should not match because top module is "tb_dut", not "tb_dut_a_b_c"
    }
    
    result = masking_no_flatten.mask_hierarchy_path(normal_test['input'])
    status = "✓ PASS" if result == normal_test['expected'] else "✗ FAIL"
    
    if result == normal_test['expected']:
        passed += 1
    else:
        failed += 1
    
    print(f"{status}: Flattened path without flattening enabled (should not match)")
    print(f"  Input:    {normal_test['input']}")
    print(f"  Expected: {normal_test['expected']} (unchanged)")
    print(f"  Got:      {result}")
    print()
    
    # Test normal path with flattening disabled
    normal_test2 = {
        'input': 'tb_dut.a.b.c',
        'expected': 'tb_dut.*.*.c'
    }
    
    result2 = masking_no_flatten.mask_hierarchy_path(normal_test2['input'])
    status2 = "✓ PASS" if result2 == normal_test2['expected'] else "✗ FAIL"
    
    if result2 == normal_test2['expected']:
        passed += 1
    else:
        failed += 1
    
    print(f"{status2}: Normal path without flattening enabled (should work)")
    print(f"  Input:    {normal_test2['input']}")
    print(f"  Expected: {normal_test2['expected']}")
    print(f"  Got:      {result2}")
    print()
    
    # Summary
    print("=" * 80)
    print(f"Test Results: {passed} passed, {failed} failed")
    print("=" * 80)
    
    return failed == 0


if __name__ == "__main__":
    success = test_flattening_masking()
    sys.exit(0 if success else 1)
