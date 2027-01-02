# free word timings: python asr_words.py voice.mp3 -> voice.mp3.words.json. Model: sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8 from the k2-fsa/sherpa-onnx GitHub release 'asr-models'; pip install sherpa-onnx
import sherpa_onnx as s,sys,subprocess,numpy as np,json
d='/tmp/asr/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/'
r=s.OfflineRecognizer.from_transducer(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',joiner=d+'joiner.int8.onnx',tokens=d+'tokens.txt',model_type='nemo_transducer',num_threads=4)
for f in sys.argv[1:]:
    a=np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i',f,'-ac','1','-ar','16000','-f','s16le','-'],capture_output=True).stdout,'<i2')/32768.
    q=r.create_stream();q.accept_waveform(16000,a.astype('float32'));r.decode_stream(q)
    print(f,q.result.text);W=[]
    for t,w in zip(q.result.timestamps,q.result.tokens):
        if w[0] in' ▁' or not W:W.append([round(t,2),w.strip(' ▁')])
        else:W[-1][1]+=w
    json.dump(W,open(f+'.words.json','w'))
