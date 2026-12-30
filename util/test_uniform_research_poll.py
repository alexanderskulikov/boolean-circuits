"""Short-probe scheduling keeps ordinary and mixed work at the default."""

import unittest

from uniform_research import controller_poll_delay


class ControllerPollTests(unittest.TestCase):
    def test_only_small_cap2_probes_use_short_polling(self):
        small=dict(low_counter=True,k=1,budget=10)
        self.assertEqual(controller_poll_delay([small,dict(small,k=2,budget=20)]),0.25)
        for tasks in ([],[dict(small,k=4)],[dict(small,budget=120)],
                      [dict(kind='sum_opt',budget=10)],[small,dict(kind='counter')]):
            self.assertEqual(controller_poll_delay(tasks),3)


if __name__=='__main__':
    unittest.main()
