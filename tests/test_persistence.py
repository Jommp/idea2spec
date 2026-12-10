"""Dos procesos Python independientes: sin memoria compartida entre invocaciones."""

import json
import os
import subprocess
import sys

WORKER = """
import json, sys
from pathlib import Path
from langgraph.types import Command
from idea2spec.config import Settings
from idea2spec.graph import build_graph, initial_state
from idea2spec.storage import persistence
from idea2spec.telemetry import Trace
from tests.fixtures import FixtureGenerator, FixtureDocs, DryRunPublisher
root=Path(sys.argv[1]); mode=sys.argv[2]; tid='c'*32
settings=Settings(data_dir=root/'state',output_dir=root/'outputs',repository='synthetic/academic')
with persistence(settings.data_dir) as (saver,store):
 graph=build_graph(settings,FixtureGenerator(),FixtureDocs(),DryRunPublisher(),saver,store,
                   Trace(root/'traces',tid,'fixture'))
 config={'configurable':{'thread_id':tid}}
 if mode=='start':
  store.put(('local_user','preferences'),'language',{'value':'English'})
  result=graph.invoke(initial_state(tid,'Catálogo académico'),config,durability="sync")
 else:
  before=graph.get_state(config).values
  assert before['draft']['stage']=='SPEC'
  result=graph.invoke(Command(resume={'action':'confirmar'}),config,durability="sync")
  new_config={'configurable':{'thread_id':'d'*32}}
  other=graph.invoke(initial_state('d'*32,'Nueva app académica'),new_config,durability="sync")
  assert other['language']=='English'
 print(json.dumps({'stage':result['stage'],'language':result['language'],
                   'approved':list(result['approved'])}))
"""


def test_reopen_process_and_store_between_threads(tmp_path):
    outputs = []
    for mode in ["start", "resume"]:
        process = subprocess.run(
            [sys.executable, "-c", WORKER, str(tmp_path), mode],
            check=True,
            capture_output=True,
            text=True,
            env=os.environ,
        )
        outputs.append(json.loads(process.stdout))
    assert outputs == [
        {"stage": "SPEC", "language": "English", "approved": []},
        {"stage": "PLAN", "language": "English", "approved": ["SPEC"]},
    ]


SAVE_WORKER = (
    WORKER[: WORKER.index(" if mode=='start':")]
    + """
 import idea2spec.graph as module
 original_generate = FixtureGenerator.generate
 def guarded_generate(self, state, language):
  if mode != 'fail-first' and state['stage'] == 'SPEC':
   raise AssertionError('approved SPEC must never regenerate')
  return original_generate(self,state,language)
 FixtureGenerator.generate = guarded_generate
 if mode.startswith('fail'):
  def fail(*args): raise OSError('synthetic disk unavailable')
  module.save_document=fail
 if mode=='fail-first':
  result=graph.invoke(initial_state(tid,'Catálogo académico'),config,durability="sync")
  result=graph.invoke(Command(resume={'action':'confirmar'}),config,durability="sync")
 else:
  before=graph.get_state(config).values
  assert before['status']=='approved/persistence_pending'
  result=graph.invoke(Command(resume={'action':'retomar'}),config,durability="sync")
 import hashlib
 spec=result['approved']['SPEC']
 print(json.dumps({'stage':result['stage'],'status':result['status'],
   'spec_hash':hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest(),
   'pending':bool(result.get('pending_save'))}))
"""
)


def test_save_failure_repeated_across_process_restarts(tmp_path):
    outputs = []
    for mode in ("fail-first", "fail-again", "recover"):
        result = subprocess.run(
            [sys.executable, "-c", SAVE_WORKER, str(tmp_path), mode],
            check=True,
            capture_output=True,
            text=True,
        )
        outputs.append(json.loads(result.stdout))
    assert outputs[0] == outputs[1]
    assert outputs[0]["pending"] is True
    assert outputs[2]["stage"] == "PLAN" and outputs[2]["pending"] is False
    assert len({row["spec_hash"] for row in outputs}) == 1


CRASH_WORKER = (
    WORKER[: WORKER.index(" if mode=='start':")]
    + """
 import hashlib, os
 if mode=='crash':
  import idea2spec.graph as module
  def crash(*args):
   (root/'expected.sha').write_text(hashlib.sha256(args[-1].encode()).hexdigest())
   os._exit(73)
  module.save_document=crash
  graph.invoke(initial_state(tid,'Catálogo académico'),config,durability='sync')
  graph.invoke(Command(resume={'action':'confirmar'}),config,durability='sync')
 else:
  snapshot=graph.get_state(config)
  assert snapshot.values['status']=='approved/persistence_pending'
  assert snapshot.values['pending_save']['sha256']==(root/'expected.sha').read_text()
  original=FixtureGenerator.generate
  def guard(self,state,language):
   assert state['stage']!='SPEC', 'approved document regenerated after abrupt exit'
   return original(self,state,language)
  FixtureGenerator.generate=guard
  result=graph.invoke(None,config,durability='sync')
  assert result['stage']=='PLAN'
  path=settings.output_dir/tid/'SPEC.md'
  assert hashlib.sha256(path.read_bytes()).hexdigest()==(root/'expected.sha').read_text()
  print('approval and exact bytes recovered after abrupt process exit')
"""
)


def test_approval_checkpoint_survives_abrupt_exit_before_file_io(tmp_path):
    crashed = subprocess.run(
        [sys.executable, "-c", CRASH_WORKER, str(tmp_path), "crash"], capture_output=True, text=True
    )
    assert crashed.returncode == 73, crashed.stderr
    recovered = subprocess.run(
        [sys.executable, "-c", CRASH_WORKER, str(tmp_path), "recover"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "exact bytes recovered" in recovered.stdout
