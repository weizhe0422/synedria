"""K006 / K007. Reconstructed prompts, synthetic replies, isolated SQLite."""
import unittest
import test_release,engine as e,knowledge
Q="""某套 Oracle 系統在執行相同 SQL、相同查詢條件的情況下，
第一次執行只需要 3 秒，第二次執行卻需要 900 秒。
請分析可能根因、提出可驗證的假設、設計最小診斷步驟及風險控管措施。
目前沒有實際執行計畫與統計資料，不得捏造已查證的結果。"""
S="""結論：耗時相差 300 倍，根因尚未確認。
分歧：優先比較計畫或先保全慢查詢等待事件。
下一步：核對計時終點，記錄阻塞鏈。
| 成員 | 核心建議 | 工程價值 |
| Codex | 比較執行統計差值 | 建"""
class Replay(unittest.TestCase):
    setUp=test_release.Live.setUp
    setUpBase=test_release.Live.setUpBase
    command=test_release.Live.command
    start=test_release.Live.start
    draft=test_release.Live.draft
    runjob=test_release.Live.runjob
    def test_chain(self):
        with self.db:self.db.execute("update memories set content='核准新版時，撤銷舊版、寫入新版與記錄事件在同一筆交易中完成。' where id=4")
        self.ask.return_value=S
        sid=self.start('快議 '+Q)
        self.runjob(sid)
        self.assertEqual(self.ask.call_count,5)
        for mode,n in [('轉辯論',4),('延續',5),('轉辯論',4)]:
            self.ask.reset_mock()
            sid=self.start(mode+' '+sid)
            self.runjob(sid)
            self.assertEqual(self.ask.call_count,n)
            for call in self.ask.call_args_list:
                info=call.args[1]
                self.assertEqual(info['topic'].count(Q),1)
                self.assertEqual(info['topic'].count('原始議題'),1)
                self.assertIn('分歧：',info['topic'])
                self.assertNotIn('| Codex',info['topic'])
                self.assertFalse(info['memory'])
    def test_overlong(self):
        self.assertNotIn('甲',e.handoff(Q,'x','甲'*900))
    def test_memory(self):
        self.assertFalse(knowledge.select(self.db,e.P,Q+' 另一交易持鎖，記錄事件'))
        self.assertTrue(knowledge.select(self.db,e.P,'M4 記憶核准'))
