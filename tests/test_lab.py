import json
from types import SimpleNamespace

import numpy as np
import pytest

from adaptive_robot.lab import ROOT, archived, fresh,new_dir,sha
from adaptive_robot.studies import estimate_torque,pid
from adaptive_robot.visuals import timing
from src.dynamics import LIMIT


def test_vs_code_observations_reproduce():
    folder=ROOT/"evidence/vscode-E03"
    meta=json.loads((folder/"run.json").read_text())
    assert meta["terminal_program"]=="vscode" and meta["seed"]==101
    assert meta["trace_sha256"]==sha(folder/"traces.npz")
    modes=meta["controllers"]
    replay=fresh("E03",modes,101)
    for mode,a in archived("E03",modes,101,folder).items():
        np.testing.assert_allclose(replay[mode],a,atol=1e-10)


def test_sensor_excitation_and_noise_units():
    assert estimate_torque(np.zeros(20),np.ones(20),.05) is None
    gain,se=estimate_torque(np.ones(100)*2,np.ones(100),.05)
    assert gain==pytest.approx(.5)
    assert se==pytest.approx(.05/20)


def test_pid_windup_and_command_limit():
    control=pid([24,5,4])
    zero=np.zeros(2)
    for _ in range(200):
        np.testing.assert_equal(control(zero,zero,(zero+10,zero,zero)),[LIMIT,LIMIT])
    np.testing.assert_equal(control(zero,zero,(zero,zero,zero)),zero)


def test_sources_and_frame_timing(tmp_path):
    with pytest.raises(FileExistsError):
        new_dir(tmp_path,"test")
    with pytest.raises(ValueError):
        archived("E03",["fixed"],99)
    with pytest.raises(ValueError):
        timing(SimpleNamespace(fps=0,speed=1.,size=(368,224)))
