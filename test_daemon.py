#!/usr/bin/env python3
"""
Daemon Test Suite
Simple tests to verify the file organizer daemon is working correctly.
"""

import os
import time
import shutil
from pathlib import Path
from daemon import DaemonConfig, FileOrganizer, Daemon


def test_config():
    """Test configuration loading"""
    print("Testing configuration...")
    
    config = DaemonConfig()
    
    # Check some default rules exist
    assert "pdf" in config.rules, "PDF rule missing"
    assert "jpg" in config.rules, "JPG rule missing"
    assert "mp3" in config.rules, "MP3 rule missing"
    
    print("✅ Configuration test passed")


def test_extension_detection():
    """Test extension extraction"""
    print("\nTesting extension detection...")
    
    test_cases = [
        ("file.pdf", "pdf"),
        ("document.PDF", "pdf"),  # Should be lowercase
        ("archive.tar.gz", "gz"),  # Gets last extension
        ("script.sh", "sh"),
        ("image.jpeg", "jpeg"),
    ]
    
    for filename, expected_ext in test_cases:
        file_path = Path(filename)
        extension = file_path.suffix.lstrip('.').lower()
        assert extension == expected_ext, f"Expected {expected_ext}, got {extension}"
        print(f"  ✓ {filename} → {extension}")
    
    print("✅ Extension detection test passed")


def test_file_organization():
    """Test file organization logic"""
    print("\nTesting file organization...")
    
    # Create temporary test directory
    test_dir = Path.home() / "daemon_test_temp"
    test_dir.mkdir(exist_ok=True)
    
    try:
        # Create a test file
        test_file = test_dir / "test_document.pdf"
        test_file.write_text("This is a test PDF")
        
        # Set up organizer
        config = DaemonConfig()
        organizer = FileOrganizer(test_dir, config)
        
        # Organize the file
        organizer._organize_file(test_file)
        
        # Check if file was moved
        expected_location = test_dir / "Documents" / "PDFs" / "test_document.pdf"
        
        assert expected_location.exists(), f"File not found at {expected_location}"
        assert not test_file.exists(), "Original file still exists"
        
        print(f"  ✓ File moved correctly to {expected_location}")
        print("✅ File organization test passed")
        
    finally:
        # Cleanup
        if test_dir.exists():
            shutil.rmtree(test_dir)


def test_naming_collision():
    """Test duplicate file handling"""
    print("\nTesting naming collision handling...")
    
    test_dir = Path.home() / "daemon_test_collision"
    test_dir.mkdir(exist_ok=True)
    
    try:
        # Create destination folder
        dest_folder = test_dir / "Documents" / "PDFs"
        dest_folder.mkdir(parents=True, exist_ok=True)
        
        # Create existing file
        existing_file = dest_folder / "report.pdf"
        existing_file.write_text("Original file")
        
        # Create new file with same name
        new_file = test_dir / "report.pdf"
        new_file.write_text("New file")
        
        # Organize
        config = DaemonConfig()
        organizer = FileOrganizer(test_dir, config)
        organizer._organize_file(new_file)
        
        # Check renamed file exists
        renamed_file = dest_folder / "report (1).pdf"
        assert renamed_file.exists(), "Renamed file not found"
        assert existing_file.exists(), "Original file was overwritten"
        
        print(f"  ✓ Original: {existing_file.name}")
        print(f"  ✓ Renamed: {renamed_file.name}")
        print("✅ Naming collision test passed")
        
    finally:
        if test_dir.exists():
            shutil.rmtree(test_dir)


def test_unknown_extension():
    """Test handling of unknown file types"""
    print("\nTesting unknown extension handling...")
    
    test_dir = Path.home() / "daemon_test_unknown"
    test_dir.mkdir(exist_ok=True)
    
    try:
        # Create file with unknown extension
        test_file = test_dir / "weird_file.xyz123"
        test_file.write_text("Unknown file type")
        
        config = DaemonConfig()
        organizer = FileOrganizer(test_dir, config)
        organizer._organize_file(test_file)
        
        # Should go to "Other" folder
        other_location = test_dir / "Other" / "weird_file.xyz123"
        assert other_location.exists(), "Unknown file not moved to Other"
        
        print(f"  ✓ Unknown file moved to: {other_location.parent}")
        print("✅ Unknown extension test passed")
        
    finally:
        if test_dir.exists():
            shutil.rmtree(test_dir)


def run_all_tests():
    """Run all test functions"""
    print("=" * 60)
    print("Download Manager Daemon Test Suite")
    print("=" * 60)
    
    tests = [
        test_config,
        test_extension_detection,
        test_file_organization,
        test_naming_collision,
        test_unknown_extension,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"❌ Test failed: {e}")
            failed += 1
        except Exception as e:
            print(f"❌ Test error: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"Test Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    if failed == 0:
        print("\n🎉 All tests passed! The daemon is working correctly.")
        return 0
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(run_all_tests())
