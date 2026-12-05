"""Tes Multi Agent Account Manager."""
import unittest

from app.db import Manager


class ManagerTest(unittest.TestCase):
    def setUp(self):
        self.m = Manager(":memory:")

    def test_agent_crud(self):
        agent = self.m.create_agent(
            {"name": "Agent Medsos", "role": "Admin Medsos BPBD",
             "provider": "Muse", "status": "aktif"})
        self.assertEqual(agent["name"], "Agent Medsos")
        updated = self.m.update_agent(agent["id"], {"status": "sibuk"})
        self.assertEqual(updated["status"], "sibuk")
        self.assertTrue(self.m.delete_agent(agent["id"]))
        self.assertIsNone(self.m.get_agent(agent["id"]))

    def test_agent_validation(self):
        with self.assertRaises(ValueError):
            self.m.create_agent({"name": ""})
        with self.assertRaises(ValueError):
            self.m.create_agent({"name": "X", "status": "tidur"})

    def test_task_assignment_and_summary(self):
        agent = self.m.create_agent({"name": "Agent Website"})
        task = self.m.create_task(
            {"title": "Perbarui berita", "agent_id": agent["id"],
             "priority": "tinggi"})
        self.assertEqual(task["agent_name"], "Agent Website")
        done = self.m.update_task(task["id"], {"status": "selesai"})
        self.assertEqual(done["status"], "selesai")
        summary = self.m.summary()
        self.assertEqual(summary["total_agents"], 1)
        self.assertEqual(summary["tasks"]["selesai"], 1)

    def test_task_unknown_agent_rejected(self):
        with self.assertRaises(ValueError):
            self.m.create_task({"title": "X", "agent_id": 999})


if __name__ == "__main__":
    unittest.main()
