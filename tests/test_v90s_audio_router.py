#!/usr/bin/env python3
from pathlib import Path
import math
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "package/audio-router-v90s/plumos_hotplug.c"


class V90SAudioRouterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = SOURCE.read_text(encoding="utf-8")

    def function_body(self, start: str, end: str) -> str:
        start_index = self.source.index(start)
        end_index = self.source.index(end, start_index)
        return self.source[start_index:end_index]

    def test_physical_buffer_size_is_captured_after_negotiation(self) -> None:
        self.assertIn("snd_pcm_uframes_t physical_buffer_size;", self.source)
        configure = self.function_body(
            "static int configure_physical", "static snd_pcm_t *open_physical"
        )
        self.assertIn("snd_pcm_uframes_t *actual_buffer", configure)
        self.assertIn("*actual_buffer = buffer;", configure)
        self.assertIn("pcm->physical_buffer_size = next_buffer_size;", self.source)

    def test_usb_occupancy_uses_bounded_pcm_ring_availability(self) -> None:
        occupancy = self.function_body(
            "static int physical_queued_frames", "static snd_pcm_sframes_t plumos_pointer"
        )
        self.assertIn("snd_pcm_avail_update(pcm->physical)", occupancy)
        self.assertIn("avail > pcm->physical_buffer_size", occupancy)
        self.assertIn("pcm->physical_buffer_size - avail", occupancy)

    def test_pointer_and_delay_do_not_use_raw_usb_delay(self) -> None:
        pointer = self.function_body(
            "static snd_pcm_sframes_t plumos_pointer", "static int plumos_prepare"
        )
        delay = self.function_body(
            "static int plumos_delay", "static int plumos_poll_descriptors_count"
        )
        self.assertIn("physical_queued_frames(pcm, &queued)", pointer)
        self.assertIn("physical_queued_frames(pcm, delayp)", delay)
        self.assertNotIn("snd_pcm_delay", pointer)
        self.assertNotIn("snd_pcm_delay", delay)
        self.assertNotIn("snd_pcm_delay(", self.source)

    def test_volume_curve_has_twenty_perceptual_steps(self) -> None:
        match = re.search(
            r"static const uint16_t volume_gain\[\] = \{(.*?)\};",
            self.source,
            re.DOTALL,
        )
        self.assertIsNotNone(match)
        gains = [int(value) for value in re.findall(r"\d+", match.group(1))]
        self.assertEqual(
            gains,
            [
                0, 16, 20, 25, 30, 38, 47, 59, 73, 91, 113,
                140, 175, 217, 270, 336, 418, 520, 646, 804, 1000,
            ],
        )
        self.assertEqual(len(gains), 21)
        self.assertEqual(gains[0], 0)
        self.assertEqual(gains[-1], 1000)
        self.assertTrue(all(a < b for a, b in zip(gains, gains[1:])))
        self.assertLessEqual(gains[1], 20)
        self.assertAlmostEqual(
            20.0 * math.log10(gains[10] / 1000.0), -18.9, delta=0.1
        )

        apply_volume = self.function_body(
            "static int16_t apply_software_volume", "static int card_has_usb_id"
        )
        self.assertIn("volume_gain[volume]", apply_volume)
        self.assertIn("VOLUME_GAIN_DENOMINATOR", apply_volume)
        self.assertIn("if (volume == VOLUME_MAX)", apply_volume)


if __name__ == "__main__":
    unittest.main()
