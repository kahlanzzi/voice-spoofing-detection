"""Paired synthetic fixtures test joins and report failures without audio/model access."""
import ast
import csv
import hashlib
import inspect
import json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest
from src.evaluation import stage16_cues as report
from src.evaluation import for_cue_metadata as exporter
from src.evaluation.stage15_report import sha256


@pytest.fixture
def metadata(tmp_path, monkeypatch):
    rows = [dict(path=f'{i}.wav', split='train' if i<2 else 'test', label='REAL' if i%2==0 else 'FAKE', group=str(i), hash='a'*64) for i in range(4)]
    table=tmp_path/'for_f3_cues.csv'
    with table.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=exporter.COLUMNS);w.writeheader()
        w.writerows([{k:r[k] for k in exporter.COLUMNS[:4]}|{'silence_frac':.1,'rms_dbfs':-20} for r in rows])
    source=report.subprocess.check_output(['git','-C',str(report.REPO),'show',exporter.F3_COMMIT+':src/preprocessing/validation.py'],text=True)
    function=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='shortcut_stats')
    data={'schema_version':1,'dataset':'for','rows':15062,'train_rows':12404,'test_rows':2658,
      'manifest_sha256':exporter.MANIFEST_SHA256,'config_sha256':exporter.CONFIG_SHA256,
      'profile_fingerprint':exporter.PROFILE_FINGERPRINT,'f3_implementation_commit':exporter.F3_COMMIT,
      'every_audio_hash_verified':True,'csv_sha256':sha256(table),
      'generator_commit':'16aee086bf0f4d922c67dd5bf2954703865a2d4d',
      'shortcut_stats_source_sha256':hashlib.sha256(ast.get_source_segment(source,function).strip().encode()).hexdigest()}
    record=tmp_path/'provenance.json';record.write_text(json.dumps(data))
    monkeypatch.setattr(report,'verified_manifest',lambda p:rows)
    return tmp_path,record,table


def test_metadata_identity_and_provenance_hash(metadata):
    folder,record,table=metadata
    rows,data=report.load_metadata(folder,sha256(record))
    assert len(rows)==4 and rows['0.wav']['silence_frac']==.1
    with pytest.raises(ValueError,match='provenance hash'):
        report.load_metadata(folder,'0'*64)


def test_modified_csv_is_refused(metadata):
    folder,record,table=metadata
    table.write_text(table.read_text().replace('-20','-30'))
    with pytest.raises(ValueError,match='CSV hash'):
        report.load_metadata(folder,sha256(record))


@pytest.mark.parametrize('change',['label','nan','fraction','identity'])
def test_rehashed_bad_metadata_still_refused(metadata,change):
    folder,record,table=metadata
    s=table.read_text()
    s=s.replace('REAL','FAKE',1) if change=='label' else s.replace('-20','nan',1) if change=='nan' else s.replace('0.1','1.1',1) if change=='fraction' else s.replace('0.wav','other.wav',1)
    table.write_text(s)
    data=json.loads(record.read_text());data['csv_sha256']=sha256(table);record.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        report.load_metadata(folder,sha256(record))


def test_model_statistics_pair_raw_scores_and_train_boundaries():
    rows={}; ids=[]
    for split in ('train','test'):
        for label in ('REAL','FAKE'):
            for i in range(12):
                path=f'{split}-{label}-{i}';rows[path]=dict(path=path,split=split,label=label,group=path,
                    subgroup='REAL' if label=='REAL' else 'FAKE_other',silence_frac=i/12,rms_dbfs=-50+i)
                if split=='test':ids.append(path)
    labels=tuple(rows[p]['label'] for p in ids)
    score=SimpleNamespace(clip_id=tuple(ids),label=labels,group_id=tuple(ids),p=None,raw_score=np.arange(24)-12)
    out=report.analyze_model(score,0,rows,n_resamples=20)
    assert out['H7_silence']['test_real_n']==12
    assert out['D43_loudness']['FAKE']['quartiles']['test_n']==12
    assert out['D43_loudness']['REAL']['spearman']['estimate']==pytest.approx(1)
    assert out['H7_silence']['FAKE_other_score'].startswith('baseline raw')


def test_report_does_not_overwrite(tmp_path):
    with pytest.raises(ValueError,match='new and outside'):
        report.write_report({},tmp_path)
    with pytest.raises(ValueError,match='new and outside'):
        report.write_report({},report.REPO/'not-allowed')
