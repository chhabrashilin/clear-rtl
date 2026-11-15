"""Quick check of the E14 positive control and one OpenTitan merge, before the full run."""
from experiments.e14_powerup import CTRL, WORK, check
from clear.families import Cand, Family, Sig, interpretations, otfifo

WORK.mkdir(parents=True, exist_ok=True)
(WORK / "pu_core.v").write_text(CTRL)
ctl = Family(name="pu", spec="control", core_file=WORK / "pu_core.v", core_module="pu_core",
             inputs=[Sig("rst"), Sig("wr"), Sig("din", 4)], outputs=[Sig("q", 4)], fixed={},
             axes={"MODE": "store"}, p_one={"wr": 0.3}, reset_init=True)
print("control:", check(Cand(ctl, (("MODE", 0),)), Cand(ctl, (("MODE", 1),)), "t_control"))
cs = interpretations(otfifo(4), "valid")
print("OT valid OZIE merge:", check(cs[0], cs[1], "t_ot"))
cs = interpretations(otfifo(4), "raw")
print("OT raw OZIE pair:", check(cs[0], cs[1], "t_ot_raw"))
