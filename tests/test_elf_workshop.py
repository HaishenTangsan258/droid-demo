import unittest

from examples.elf_workshop import prepare_sleigh


class WorkshopTests(unittest.TestCase):
    def test_launch_checklist_is_complete(self):
        self.assertEqual(
            prepare_sleigh(),
            {
                "sleigh_bell": "launch-ready",
                "gift_route": "packed",
                "reindeer": "night-crew-ready",
            },
        )


if __name__ == "__main__":
    unittest.main()
