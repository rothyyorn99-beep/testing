import json
import sys
import xml.etree.ElementTree as ET
import time
from datetime import datetime
from keywords import MyKeywords
from robot.rebot import rebot

# Robot-compatible timestamp with milliseconds
def robot_timestamp():
    return datetime.now().strftime("%Y%m%d %H:%M:%S.%f")[:-3]

# Convert seconds to milliseconds
def elapsed_ms(start, end):
    return int((end - start) * 1000)

def run_tests(json_file, output_xml="output.xml"):
    with open(json_file, "r") as f:
        tests = json.load(f)

    keywords = MyKeywords()
    all_passed = True

    # Robot-style XML root
    root = ET.Element("robot", generated=robot_timestamp())
    suite = ET.SubElement(root, "suite", name="JSON Test Suite")
    suite_start_time = time.time()

    for test_name, steps in tests.items():
        print(f"\n🚀 Running test: {test_name}")
        test_start_time = time.time()
        test_el = ET.SubElement(suite, "test", name=test_name)
        test_result_status = "PASS"

        for step in steps:
            kw_name = step["keyword"]
            args = step.get("args", [])
            func = getattr(keywords, kw_name, None)

            kw_start_time = time.time()
            kw_start_ts = robot_timestamp()

            # Create keyword element
            kw_el = ET.SubElement(test_el, "kw", name=kw_name)
            status_el = ET.SubElement(
                kw_el,
                "status",
                status="PASS",
                starttime=kw_start_ts,
                endtime=kw_start_ts,
                elapsedtime="0"
            )

            if not func:
                status_el.set("status", "FAIL")
                status_el.text = f"Unknown keyword: {kw_name}"
                test_result_status = "FAIL"
                all_passed = False
                continue

            try:
                func(*args)
            except Exception as e:
                status_el.set("status", "FAIL")
                status_el.text = str(e)
                test_result_status = "FAIL"
                all_passed = False

            # Set keyword endtime and elapsed
            kw_end_time = time.time()
            status_el.set("endtime", robot_timestamp())
            status_el.set("elapsedtime", str(elapsed_ms(kw_start_time, kw_end_time)))

        # Add final test status
        test_end_time = time.time()
        ET.SubElement(
            test_el,
            "status",
            status=test_result_status,
            starttime=robot_timestamp(),
            endtime=robot_timestamp(),
            elapsedtime=str(elapsed_ms(test_start_time, test_end_time))
        )

    # Suite final status
    suite_end_time = time.time()
    ET.SubElement(
        suite,
        "status",
        status="PASS" if all_passed else "FAIL",
        starttime=robot_timestamp(),
        endtime=robot_timestamp(),
        elapsedtime=str(elapsed_ms(suite_start_time, suite_end_time))
    )

    # Save output.xml
    tree = ET.ElementTree(root)
    tree.write(output_xml, encoding="utf-8", xml_declaration=True)

    return all_passed, output_xml

if __name__ == "__main__":
    success, output_xml = run_tests("tests.json")

    # Automatically generate Robot Framework report.html and log.html
    rebot(output_xml, report="report.html", log="log.html")

    # Exit code for CI/CD
    sys.exit(0 if success else 1)
