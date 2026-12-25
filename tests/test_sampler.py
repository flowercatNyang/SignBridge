import unittest
from pathlib import Path

from modules.vocabulary import LABEL_MAP
from modules.data import BalancedDomainBatchSampler, Sample


class BalancedDomainBatchSamplerTest(unittest.TestCase):
    def test_each_batch_has_equal_domains(self):
        samples = []
        for key, label in LABEL_MAP.items():
            samples.append(Sample(Path("expert"), label, key, "expert", "e"))
            samples.append(Sample(Path("team"), label, key, "team", "t"))
        sampler = BalancedDomainBatchSampler(samples, batch_size=10)

        batch = next(iter(sampler))
        domains = [samples[index].domain for index in batch]

        self.assertEqual(domains.count("expert"), 5)
        self.assertEqual(domains.count("team"), 5)


if __name__ == "__main__":
    unittest.main()
