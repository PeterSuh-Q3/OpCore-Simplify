import unittest

from Scripts.report_validator import ReportValidator


class AcpiPathTests(unittest.TestCase):
    def test_system_devices_preserve_valid_namespace_paths(self):
        validator = ReportValidator()
        paths = (
            r"\_TZ_.FAN0",
            r"\_TZ_.FAN3",
            r"\AMW0",
            r"\_SB.PCI0",
            r"\_SB_.PCI0.RP01",
            "_SB.PCI0",
            r"\_PR_.CPU0",
            r"\_GPE._L00",
            r"\_SB",
        )
        devices = {
            f"device{i}": {"Bus Type": "ACPI", "ACPI Path": path}
            for i, path in enumerate(paths)
        }
        rule = validator.SCHEMA["schema"]["System Devices"]
        result = validator._validate_node(devices, rule, "Root.System Devices")
        self.assertEqual(validator.errors, [])
        self.assertEqual(result, devices)

    def test_malformed_paths_are_still_rejected(self):
        for path in ("", "\\", r"\_TZ_..FAN3", r"\_SB.1234",
                     r"\_SB.TOOLONG", r"\_SB.pci0", r"\_SB/PCI0",
                     r"\_SB.PCI0.", r"\\_SB.PCI0", "_SB.PCI0\n"):
            with self.subTest(path=path):
                validator = ReportValidator()
                rule = {"type": str, "pattern": validator.PATTERNS["acpi_path"]}
                self.assertIsNone(validator._validate_node(path, rule, "ACPI Path"))
                self.assertTrue(validator.errors)
