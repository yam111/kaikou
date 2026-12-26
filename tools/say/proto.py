# 聲音 → 聽力模型吃的特徵（跟 js/hear.js 的算法一樣）
import numpy as np, onnxruntime as ort, kaldi_native_fbank as knf


def sess(p, th=1):
    o = ort.SessionOptions(); o.intra_op_num_threads = th; o.inter_op_num_threads = 1; o.log_severity_level = 3
    return ort.InferenceSession(p, o, providers=['CPUExecutionProvider'])


def fbank(x):
    o = knf.FbankOptions(); o.frame_opts.samp_freq = 16000; o.frame_opts.dither = 0; o.frame_opts.snip_edges = False
    o.frame_opts.window_type = 'povey'; o.mel_opts.num_bins = 80; o.mel_opts.high_freq = -400
    f = knf.OnlineFbank(o); f.accept_waveform(16000, x.tolist()); f.input_finished()
    return np.stack([f.get_frame(i) for i in range(f.num_frames_ready)]).astype(np.float32)
