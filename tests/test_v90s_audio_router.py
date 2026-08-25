#!/usr/bin/env python3
from pathlib import Path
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


if __name__ == "__main__":
    unittest.main()
