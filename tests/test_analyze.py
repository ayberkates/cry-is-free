import unittest,json,math
from analyze import analyze,wilson,form

def row(tag='x',result='victory',league='Ultimate Champion',mode='Ranked',level=16):
    a=['a-hero','b-ev1','c','d','e','f','g','h']; b=['x','b-ev1','c','d','e','f','g','h']
    def side(cards,lv): return {'players':[{'deck':[{'card_key':c,'level':lv} for c in cards]}]}
    return {'replay_tag':tag,'result':result,'ranked_league':league,'game_mode':mode,'payload_json':json.dumps({'battle':{'team':side(a,level),'opponent':side(b,15)}})}
class Tests(unittest.TestCase):
    def test_mirror(self):
        g=analyze([row()])['groups']['All ranked']; c={x['key']:x for x in g['cards']}
        self.assertEqual(c['b-ev1']['usage'],1); self.assertIsNone(c['b-ev1']['win_rate']); self.assertEqual(c['a-hero']['win_rate'],1)
    def test_duplicate(self): self.assertEqual(analyze([row(),row()])['quality']['included'],1)
    def test_draw(self): self.assertEqual(analyze([row(result='draw')])['groups']['All ranked']['draws'],1)
    def test_defeat(self): self.assertEqual(analyze([row(result='defeat')])['groups']['All ranked']['levels']['higher_wins'],0)
    def test_mode(self): self.assertEqual(analyze([row(mode='Grand Challenge')])['quality']['excluded_mode'],1)
    def test_wilson(self): self.assertAlmostEqual(wilson(50,100)[0],.4038315,places=5)
    def test_entropy(self): self.assertTrue(0<analyze([row()])['groups']['All ranked']['normalized_entropy']<=1)
    def test_form(self): self.assertEqual(form('mini-pekka-hero'),'Hero')
    def test_invalid(self): self.assertEqual(analyze([{'replay_tag':'z','payload_json':'{}'}])['quality']['invalid'],1)
    def test_equal_level(self): self.assertEqual(analyze([row(level=15)])['groups']['All ranked']['levels']['equal'],1)
if __name__=='__main__': unittest.main()
