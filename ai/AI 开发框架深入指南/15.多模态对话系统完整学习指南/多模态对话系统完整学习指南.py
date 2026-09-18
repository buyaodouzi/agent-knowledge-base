# -*- coding: utf-8 -*-
"""
多模态对话系统完整学习指南
文本、图像、音频、视频的统一理解与生成

对应总纲(0.py) 二十(C4): 多模态对话系统

目录:
一、多模态概述
二、文本模态处理
三、图像模态处理
四、音频模态处理
五、视频模态处理
六、跨模态对齐与融合
七、多模态对话管理
八、多模态 RAG
九、生产化实践
十、最佳实践总结

兼容性说明:
- 目标 Python 版本: 3.6.8
- 使用纯 Python 实现核心逻辑，无第三方依赖
- 实际使用: pip install torch transformers pillow librosa opencv-python
"""

import re
import json
import time
import math
import random
import hashlib
import base64
from collections import defaultdict, deque
from abc import ABCMeta, abstractmethod

# ============================================================
# 一、多模态概述
# ============================================================

print("=" * 60)
print("一、多模态概述")
print("=" * 60)

print("""
1. 什么是多模态?

多模态 (Multimodal) = 多种信息模态的统一处理

模态类型:
- 文本 (Text): 自然语言
- 图像 (Image): 图片、截图
- 音频 (Audio): 语音、音乐
- 视频 (Video): 时序图像 + 音频
- 表格 (Table): 结构化数据
- 代码 (Code): 编程语言

┌──────────────────────────────────────────────────┐
│ 多模态对话系统 │
│ │
│ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ │
│ │ 文本 │ │ 图像 │ │ 音频 │ │ 视频 │ │
│ │ Encoder│ │ Encoder│ │ Encoder│ │ Encoder│ │
│ └───┬────┘ └───┬────┘ └───┬────┘ └───┬────┘ │
│ │ │ │ │ │
│ └──────────┴──────────┴──────────┘ │
│ │ │
│ ┌──────┴──────┐ │
│ │ 融合层 │ │
│ │ (Fusion) │ │
│ └──────┬──────┘ │
│ │ │
│ ┌──────┴──────┐ │
│ │ LLM 大脑 │ │
│ └──────┬──────┘ │
│ │ │
│ ┌──────┴──────┐ │
│ │ 多模态输出 │ │
│ └─────────────┘ │
└──────────────────────────────────────────────────┘

2. 多模态能力:

┌──────────────┬──────────────────────────────────────┐
│ 能力 │ 说明 │
├──────────────┼──────────────────────────────────────┤
│ 图像理解 │ 看图说话、图像问答、OCR │
│ 图像生成 │ 文生图、图生图、图像编辑 │
│ 语音识别 │ ASR: 语音转文字 │
│ 语音合成 │ TTS: 文字转语音 │
│ 视频理解 │ 视频摘要、视频问答 │
│ 跨模态检索 │ 文搜图、图搜文 │
│ 跨模态推理 │ 图文联合推理 │
└──────────────┴──────────────────────────────────────┘

3. 主流多模态模型:
- GPT-4o: OpenAI 全模态模型
- Claude 3.5: Anthropic 视觉理解
- Gemini: Google 多模态
- LLaVA: 开源图文模型
- Qwen-VL: 阿里通义千问视觉
- Whisper: OpenAI 语音识别
""")

# ============================================================
# 二、文本模态处理
# ============================================================

print("=" * 60)
print("二、文本模态处理")
print("=" * 60)

print("""
文本处理: 分词 → 编码 → 语义表示
""")


class TextEncoder(object):
    """文本编码器 (简化版)"""

    def __init__(self, vocab_size=5000, dim=256):
        self.vocab_size = vocab_size
        self.dim = dim
        self.token_to_id = {}
        self.id_to_token = {}
        self._next_id = 0

    def tokenize(self, text):
        """简单分词 (按字+词)"""
        tokens = []
        i = 0
        while i < len(text):
            # 尝试匹配 2-gram
            if i + 2 <= len(text):
                bigram = text[i:i + 2]
                if bigram in self.token_to_id:
                    tokens.append(bigram)
                    i += 2
                    continue
            tokens.append(text[i])
            i += 1
        return tokens

    def encode(self, text):
        """编码文本为向量 (模拟 Embedding)"""
        tokens = self.tokenize(text)

        # 为新 token 分配 ID
        for token in tokens:
            if token not in self.token_to_id:
                token_id = self._next_id
                self.token_to_id[token] = token_id
                self.id_to_token[token_id] = token
                self._next_id += 1

        # 生成向量 (模拟: 基于字符的哈希向量)
        vector = [0.0] * self.dim
        for token in tokens:
            h = int(hashlib.md5(token.encode()).hexdigest(), 16)
            for i in range(min(8, self.dim)):
                vector[i] += ((h >> (i * 4)) & 0xF) / 15.0

        # 归一化
        norm = math.sqrt(sum(v * v for v in vector))
        if norm > 0:
            vector = [v / norm for v in vector]

        return {
            "tokens": tokens,
            "token_ids": [self.token_to_id[t] for t in tokens],
            "embedding": vector[:64] # 返回前64维
        }

    def decode(self, token_ids):
        """解码"""
        return "".join(self.id_to_token.get(tid, "?") for tid in token_ids)


# 测试文本编码
encoder = TextEncoder(dim=256)

texts = ["什么是人工智能？", "Python是一种编程语言"]
for text in texts:
    result = encoder.encode(text)
    print("\n文本: {}".format(text))
    print(" 分词: {}".format(result["tokens"]))
    print(" Token IDs: {}".format(result["token_ids"]))
    print(" Embedding 维度: {}".format(len(result["embedding"])))


# ============================================================
# 三、图像模态处理
# ============================================================

print("\n" + "=" * 60)
print("三、图像模态处理")
print("=" * 60)

print("""
图像处理流程:
图像 → 预处理 → 特征提取 → Patch化 → 编码 → 视觉特征

Vision Transformer (ViT) 原理:
图像 → 切分为 Patch → 线性投影 → 加位置编码 → Transformer 编码
""")


class ImageProcessor(object):
    """图像处理器 (简化模拟)"""

    def __init__(self, patch_size=16, image_size=224):
        self.patch_size = patch_size
        self.image_size = image_size
        self.num_patches = (image_size // patch_size) ** 2

    def simulate_image(self, width=224, height=224, seed=42):
        """生成模拟图像数据 (像素值)"""
        random.seed(seed)
        # 用简单的模式生成假图像
        pixels = []
        for y in range(height):
            row = []
            for x in range(width):
                # 渐变 + 噪声
                r = (x * 255 // width + random.randint(-10, 10)) % 256
                g = (y * 255 // height + random.randint(-10, 10)) % 256
                b = ((x + y) * 255 // (width + height) + random.randint(-10, 10)) % 256
                row.append((r, g, b))
            pixels.append(row)
        return pixels

    def to_patches(self, image):
        """将图像切分为 Patch"""
        patches = []
        h = len(image)
        w = len(image[0]) if h > 0 else 0

        for py in range(0, h - self.patch_size + 1, self.patch_size):
            for px in range(0, w - self.patch_size + 1, self.patch_size):
                patch = []
                for dy in range(self.patch_size):
                    row = image[py + dy][px:px + self.patch_size]
                    patch.append(row)
                patches.append(patch)

        return patches

    def patch_to_vector(self, patch):
        """将 Patch 转为向量 (展平 + 统计)"""
        # 简化: 计算每个通道的均值和方差
        r_vals = []
        g_vals = []
        b_vals = []

        for row in patch:
            for pixel in row:
                r_vals.append(pixel[0])
                g_vals.append(pixel[1])
                b_vals.append(pixel[2])

        r_mean = sum(r_vals) / len(r_vals) if r_vals else 0
        g_mean = sum(g_vals) / len(g_vals) if g_vals else 0
        b_mean = sum(b_vals) / len(b_vals) if b_vals else 0

        r_var = sum((v - r_mean) ** 2 for v in r_vals) / max(len(r_vals), 1)
        g_var = sum((v - g_mean) ** 2 for v in g_vals) / max(len(g_vals), 1)
        b_var = sum((v - b_mean) ** 2 for v in b_vals) / max(len(b_vals), 1)

        return [r_mean / 255, g_mean / 255, b_mean / 255,
            r_var / 65025, g_var / 65025, b_var / 65025]

    def encode(self, image):
        """编码图像为特征序列"""
        patches = self.to_patches(image)
        patch_vectors = [self.patch_to_vector(p) for p in patches]

        # 加位置编码 (简化)
        pos_encoded = []
        for i, pv in enumerate(patch_vectors):
            # 简单位置编码
            pos = [math.sin(i / 10000 ** (j / 6)) for j in range(6)]
            combined = [a + b for a, b in zip(pv, pos)]
            pos_encoded.append(combined)

        return {
            "num_patches": len(patches),
            "patch_size": self.patch_size,
            "features": pos_encoded[:10], # 只显示前10个
            "total_dim": len(pos_encoded) * 6
        }

    def describe_image(self, image):
        """生成图像描述 (模拟)"""
        stats = self.encode(image)
        # 基于特征生成描述
        descriptions = []
        if stats["num_patches"] > 100:
            descriptions.append("高分辨率图像")
        if stats["features"]:
            avg_brightness = sum(sum(f[:3]) for f in stats["features"][:10]) / 30
            if avg_brightness > 0.5:
                descriptions.append("明亮色调")
            else:
                descriptions.append("暗色调")
        return "图像描述: {}，包含 {} 个 Patch".format(
            "，".join(descriptions), stats["num_patches"])


# 测试图像处理
processor = ImageProcessor(patch_size=32, image_size=224)

# 生成模拟图像
image = processor.simulate_image(width=224, height=224)

# 处理
result = processor.encode(image)
print("\n图像编码结果:")
print(" Patch 数量: {}".format(result["num_patches"]))
print(" Patch 大小: {}".format(result["patch_size"]))
print(" 总特征维度: {}".format(result["total_dim"]))
print(" 前3个 Patch 特征:")
for i, feat in enumerate(result["features"][:3]):
    print(" Patch {}: {}".format(i, [round(f, 3) for f in feat]))

# 图像描述
print("\n " + processor.describe_image(image))


# ============================================================
# 四、音频模态处理
# ============================================================

print("\n" + "=" * 60)
print("四、音频模态处理")
print("=" * 60)

print("""
音频处理:
ASR (语音识别): 音频 → 文字
TTS (语音合成): 文字 → 音频
音频分析: 情感、音色、环境音

Whisper 模型架构:
音频 → Mel 频谱图 → Encoder → Decoder → 文字
""")


class AudioProcessor(object):
    """音频处理器 (简化模拟)"""

    def __init__(self, sample_rate=16000, n_mels=80):
        self.sample_rate = sample_rate
        self.n_mels = n_mels

    def simulate_audio(self, duration=2.0, seed=42):
        """生成模拟音频数据"""
        random.seed(seed)
        n_samples = int(self.sample_rate * duration)
        samples = []
        for i in range(n_samples):
            # 简化的语音信号: 基频 + 谐波 + 噪声
            t = i / self.sample_rate
            fundamental = 150 * math.sin(2 * math.pi * 200 * t)
            harmonic = 50 * math.sin(2 * math.pi * 400 * t)
            noise = random.uniform(-20, 20)
            sample = fundamental + harmonic + noise
            samples.append(sample)
        return samples

    def to_mel_spectrogram(self, samples, frame_size=400, hop_size=160):
        """转换为 Mel 频谱图 (简化)"""
        frames = []
        for i in range(0, len(samples) - frame_size, hop_size):
            frame = samples[i:i + frame_size]
            # 简化: 使用能量分布代替 FFT
            mel_bins = []
            for m in range(self.n_mels):
                # 模拟 Mel 滤波器
                start = int(m * frame_size / self.n_mels)
                end = int((m + 1) * frame_size / self.n_mels)
                energy = sum(s * s for s in frame[start:end]) / max(end - start, 1)
                mel_bins.append(math.log(max(energy, 1e-10)))

            frames.append(mel_bins)

        return frames

    def speech_to_text(self, samples):
        """语音识别 (模拟 ASR)"""
        # 基于能量模式生成模拟文本
        total_energy = sum(s * s for s in samples) / len(samples)

        if total_energy > 1000:
            return {
                "text": "这是语音识别的结果",
                "confidence": 0.92,
                "language": "zh"
            }
        elif total_energy > 500:
            return {
                "text": "部分识别内容",
                "confidence": 0.75,
                "language": "zh"
            }
        else:
            return {
                "text": "",
                "confidence": 0.3,
                "language": "unknown"
            }

    def text_to_speech(self, text):
        """语音合成 (模拟 TTS)"""
        # 生成模拟音频参数
        duration = len(text) * 0.15 # 每字 0.15 秒
        return {
            "text": text,
            "duration": duration,
            "sample_rate": self.sample_rate,
            "num_samples": int(self.sample_rate * duration),
            "format": "wav",
            "voice": "default"
        }

    def analyze_emotion(self, samples):
        """音频情感分析 (模拟)"""
        # 基于能量和频率分析
        avg_energy = sum(abs(s) for s in samples) / len(samples)
        if avg_energy > 100:
            emotion = "excited"
        elif avg_energy > 50:
            emotion = "neutral"
        else:
            emotion = "calm"

        return {"emotion": emotion, "energy": avg_energy}


# 测试音频处理
audio_proc = AudioProcessor(sample_rate=16000)

# 生成模拟音频
audio = audio_proc.simulate_audio(duration=2.0)

# Mel 频谱图
mel = audio_proc.to_mel_spectrogram(audio)
print("\n音频处理结果:")
print(" 采样率: {} Hz".format(audio_proc.sample_rate))
print(" 音频长度: {} 样本 ({:.1f}s)".format(len(audio), len(audio) / audio_proc.sample_rate))
print(" Mel 频谱图: {} 帧 × {} 维".format(len(mel), audio_proc.n_mels))

# ASR
asr_result = audio_proc.speech_to_text(audio)
print("\n ASR 结果: '{}' (置信度: {:.0%})".format(
    asr_result["text"], asr_result["confidence"]))

# TTS
tts_result = audio_proc.text_to_speech("你好世界")
print("\n TTS 结果: 时长 {:.1f}s, 格式 {}".format(
    tts_result["duration"], tts_result["format"]))

# 情感分析
emotion = audio_proc.analyze_emotion(audio)
print("\n 情感分析: {} (能量: {:.1f})".format(
    emotion["emotion"], emotion["energy"]))


# ============================================================
# 五、视频模态处理
# ============================================================

print("\n" + "=" * 60)
print("五、视频模态处理")
print("=" * 60)

print("""
视频处理:
视频 = 图像序列 + 音频

处理流程:
1. 抽帧: 按帧率提取关键帧
2. 空间编码: 每帧图像编码
3. 时序编码: 帧间关系建模
4. 音频处理: 分离音频流
5. 融合: 视觉 + 音频联合表示
""")


class VideoProcessor(object):
    """视频处理器 (简化模拟)"""

    def __init__(self, fps=30):
        self.fps = fps
        self.image_proc = ImageProcessor(patch_size=32, image_size=224)

    def simulate_video(self, duration=5.0, seed=42):
        """生成模拟视频 (帧序列)"""
        random.seed(seed)
        num_frames = int(self.fps * duration)
        frames = []

        for i in range(num_frames):
            # 每帧是一个模拟图像
            frame = self.image_proc.simulate_image(
                width=224, height=224, seed=seed + i
            )
            frames.append(frame)

        return {
            "frames": frames,
            "fps": self.fps,
            "duration": duration,
            "num_frames": num_frames,
            "resolution": "224x224"
        }

    def extract_keyframes(self, video, interval=1.0):
        """提取关键帧"""
        frames = video["frames"]
        frame_interval = int(self.fps * interval)
        keyframes = frames[::frame_interval]

        return {
            "keyframes": keyframes,
            "num_keyframes": len(keyframes),
            "interval": interval
        }

    def encode_video(self, video):
        """视频编码 (简化)"""
        keyframes_data = self.extract_keyframes(video)
        keyframes = keyframes_data["keyframes"]

        # 编码每帧
        frame_features = []
        for i, frame in enumerate(keyframes):
            feat = self.image_proc.encode(frame)
            frame_features.append({
                "frame_idx": i,
                "num_patches": feat["num_patches"],
                "feature_dim": feat["total_dim"]
            })

        # 时序聚合
        total_dim = sum(f["feature_dim"] for f in frame_features)

        return {
            "total_frames": video["num_frames"],
            "keyframes": keyframes_data["num_keyframes"],
            "duration": video["duration"],
            "fps": video["fps"],
            "frame_features": frame_features,
            "total_feature_dim": total_dim
        }

    def video_summary(self, video):
        """视频摘要 (模拟)"""
        stats = self.encode_video(video)

        return {
            "summary": "视频时长 {:.1f}s, 共 {} 帧, 提取 {} 个关键帧".format(
                stats["duration"], stats["total_frames"], stats["keyframes"]),
            "duration": stats["duration"],
            "num_frames": stats["total_frames"],
            "keyframes": stats["keyframes"],
            "resolution": video["resolution"]
        }


# 测试视频处理
video_proc = VideoProcessor(fps=30)

# 降低帧率避免太慢
video_proc.fps = 10
video = video_proc.simulate_video(duration=3.0)

result = video_proc.encode_video(video)
print("\n视频处理结果:")
print(" 帧率: {} fps".format(result["fps"]))
print(" 总帧数: {}".format(result["total_frames"]))
print(" 关键帧数: {}".format(result["keyframes"]))
print(" 时长: {:.1f}s".format(result["duration"]))

summary = video_proc.video_summary(video)
print("\n 摘要: {}".format(summary["summary"]))

# ============================================================
# 六、跨模态对齐与融合
# ============================================================

print("\n" + "=" * 60)
print("六、跨模态对齐与融合")
print("=" * 60)

print("""
跨模态对齐:
将不同模态映射到统一语义空间
- 文本 "猫" 和 猫的图片 在同一空间中距离近

融合策略:
1. 早期融合 (Early Fusion): 原始数据级融合
2. 晚期融合 (Late Fusion): 特征/决策级融合
3. 混合融合 (Hybrid Fusion): 多层次融合

┌────────────────────────────────────────────────┐
│ 跨模态融合架构 │
│ │
│ 文本 → TextEncoder → [0.2, 0.5, ...] │
│ ↘ │
│ 图像 → VisionEncoder → [0.3, 0.4, ...] → 融合 │
│ ↗ │
│ 音频 → AudioEncoder → [0.1, 0.6, ...] │
│ │
│ 融合方式: 拼接 / 加权求和 / Cross-Attention │
└────────────────────────────────────────────────┘
""")


class ModalityEncoder(object):
    """统一模态编码器"""

    def __init__(self, output_dim=128):
        self.output_dim = output_dim
        self.text_encoder = TextEncoder(dim=256)
        self.image_processor = ImageProcessor(patch_size=32, image_size=224)

    def encode_text(self, text):
        """编码文本"""
        result = self.text_encoder.encode(text)
        # 截断或填充到统一维度
        embedding = result["embedding"]
        return self._normalize_dim(embedding)

    def encode_image(self, image):
        """编码图像"""
        result = self.image_processor.encode(image)
        # 取 Patch 特征的平均
        features = result["features"]
        if features:
            avg = [0.0] * 6
            for f in features:
                for i in range(6):
                    avg[i] += f[i]
            avg = [v / len(features) for v in avg]
        else:
            avg = [0.0] * 6
        return self._normalize_dim(avg)

    def _normalize_dim(self, vector):
        """标准化到统一维度"""
        if len(vector) > self.output_dim:
            return vector[:self.output_dim]
        elif len(vector) < self.output_dim:
            return vector + [0.0] * (self.output_dim - len(vector))
        return vector


class MultimodalFusion(object):
    """多模态融合器"""

    def __init__(self, output_dim=128):
        self.output_dim = output_dim
        self.encoder = ModalityEncoder(output_dim=output_dim)

    def concat_fusion(self, embeddings):
        """拼接融合"""
        concat = []
        for emb in embeddings:
            concat.extend(emb)
        # 截断到固定维度
        return concat[:self.output_dim]

    def weighted_fusion(self, embeddings, weights=None):
        """加权融合"""
        if weights is None:
            weights = [1.0 / len(embeddings)] * len(embeddings)

        result = [0.0] * self.output_dim
        for emb, w in zip(embeddings, weights):
            for i in range(min(len(result), len(emb))):
                result[i] += emb[i] * w

        # 归一化
        norm = math.sqrt(sum(v * v for v in result))
        if norm > 0:
            result = [v / norm for v in result]

        return result

    def attention_fusion(self, embeddings):
        """注意力融合 (简化)"""
        # 计算每个模态的注意力权重
        energies = []
        for emb in embeddings:
            energy = sum(abs(v) for v in emb) / len(emb)
            energies.append(energy)

        total = sum(energies)
        if total > 0:
            weights = [e / total for e in energies]
        else:
            weights = [1.0 / len(embeddings)] * len(embeddings)

        return self.weighted_fusion(embeddings, weights), weights


# 测试跨模态融合
fusion = MultimodalFusion(output_dim=64)

# 准备多模态输入
text_emb = fusion.encoder.encode_text("一只猫在草地上")
image_emb = fusion.encoder.encode_image(processor.simulate_image(seed=42))
audio_emb = fusion.encoder.encode_text("猫的声音") # 简化: 用文本代替音频

print("\n--- 跨模态融合测试 ---")
print("文本 Embedding 维度: {}".format(len(text_emb)))
print("图像 Embedding 维度: {}".format(len(image_emb)))
print("音频 Embedding 维度: {}".format(len(audio_emb)))

# 拼接融合
concat_result = fusion.concat_fusion([text_emb, image_emb])
print("\n拼接融合: 维度 {}".format(len(concat_result)))

# 加权融合
weighted_result = fusion.weighted_fusion(
    [text_emb, image_emb, audio_emb],
    weights=[0.5, 0.3, 0.2]
)
print("加权融合: 维度 {}".format(len(weighted_result)))

# 注意力融合
attn_result, attn_weights = fusion.attention_fusion([text_emb, image_emb, audio_emb])
print("注意力融合: 维度 {}".format(len(attn_result)))
print("注意力权重: {}".format([round(w, 3) for w in attn_weights]))


# ============================================================
# 七、多模态对话管理
# ============================================================

print("\n" + "=" * 60)
print("七、多模态对话管理")
print("=" * 60)

print("""
多模态对话: 用户可以混合使用文本、图片、语音进行对话

用户: [图片] + "这张图里有什么？"
AI: "图片中有..."

用户: "唱首歌" (语音输入)
AI: [生成语音回复]
""")


class MultimodalMessage(object):
    """多模态消息"""

    def __init__(self, role="user"):
        self.role = role
        self.content = [] # [ContentPart, ...]

    def add_text(self, text):
        """添加文本"""
        self.content.append({"type": "text", "data": text})

    def add_image(self, image_data, source="upload"):
        """添加图像"""
        self.content.append({"type": "image", "data": image_data, "source": source})

    def add_audio(self, audio_data, format="wav"):
        """添加音频"""
        self.content.append({"type": "audio", "data": audio_data, "format": format})

    def add_video(self, video_data, duration=None):
        """添加视频"""
        self.content.append({"type": "video", "data": video_data, "duration": duration})

    def get_texts(self):
        """获取所有文本"""
        return [c["data"] for c in self.content if c["type"] == "text"]

    def get_images(self):
        """获取所有图像"""
        return [c for c in self.content if c["type"] == "image"]

    def get_audios(self):
        """获取所有音频"""
        return [c for c in self.content if c["type"] == "audio"]

    def has_multimodal(self):
        """是否包含多模态内容"""
        types = set(c["type"] for c in self.content)
        return len(types) > 1 or "image" in types or "audio" in types

    def to_dict(self):
        return {
            "role": self.role,
            "content": self.content
        }

    def __repr__(self):
        types = [c["type"] for c in self.content]
        return "MultimodalMessage(role={}, parts={})".format(self.role, types)


class MultimodalDialogManager(object):
    """多模态对话管理器"""

    def __init__(self):
        self.history = []
        self.fusion = MultimodalFusion(output_dim=64)
        self.max_history = 20

    def process_message(self, message):
        """处理多模态消息"""
        self.history.append(message)

        # 分析消息内容
        texts = message.get_texts()
        images = message.get_images()
        audios = message.get_audios()

        print("\n[Dialog] 收到消息:")
        print(" 文本: {}".format(texts))
        print(" 图像: {} 张".format(len(images)))
        print(" 音频: {} 段".format(len(audios)))

        # 生成响应
        response = MultimodalMessage(role="assistant")

        if images and texts:
            # 图文问答
            query = texts[0]
            response.add_text("根据图片分析: 这张图片包含了相关内容。关于 '{}' 的问题，我的回答是...".format(query))
        elif audios and not texts:
            # 语音输入
            response.add_text("我听到了你的语音消息。回复: 这是文字回复。")
            # 也可以语音回复
            response.add_audio({"duration": 2.0}, format="wav")
        elif texts:
            # 纯文本
            query = texts[0]
            response.add_text("收到你的问题: '{}'。这是我的回复。".format(query))
        else:
            response.add_text("我能帮你什么？")

        self.history.append(response)
        # 限制历史
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]

        return response

    def get_context(self, last_n=5):
        """获取对话上下文"""
        return [msg.to_dict() for msg in self.history[-last_n:]]


# 测试多模态对话
dialog = MultimodalDialogManager()

# 场景1: 图文问答
msg1 = MultimodalMessage(role="user")
msg1.add_image({"path": "/data/photo.jpg"})
msg1.add_text("这张图片里有什么？")
resp1 = dialog.process_message(msg1)
print("\nAI 回复: {}".format(resp1.get_texts()))

# 场景2: 语音输入
msg2 = MultimodalMessage(role="user")
msg2.add_audio({"duration": 3.0})
resp2 = dialog.process_message(msg2)
print("\nAI 回复: {}".format(resp2.get_texts()))

# 场景3: 纯文本
msg3 = MultimodalMessage(role="user")
msg3.add_text("帮我解释什么是深度学习")
resp3 = dialog.process_message(msg3)
print("\nAI 回复: {}".format(resp3.get_texts()))

# 场景4: 多模态混合
msg4 = MultimodalMessage(role="user")
msg4.add_text("这张图片里的动物是什么？")
msg4.add_image({"path": "/data/cat.jpg"})
msg4.add_audio({"duration": 1.0})
resp4 = dialog.process_message(msg4)
print("\nAI 回复: {}".format(resp4.get_texts()))

print("\n对话历史长度: {}".format(len(dialog.history)))


# ============================================================
# 八、多模态 RAG
# ============================================================

print("\n" + "=" * 60)
print("八、多模态 RAG")
print("=" * 60)

print("""
多模态 RAG:
不仅能检索文本文档，还能检索图片、表格等

流程:
1. 多模态文档入库: 文本+图片统一编码入库
2. 多模态查询: 用户可以用文字或图片查询
3. 跨模态检索: 文搜图、图搜文
4. 多模态生成: 结合检索到的多模态内容生成回复
""")


class MultimodalDocument(object):
    """多模态文档"""

    def __init__(self, doc_id, title=""):
        self.doc_id = doc_id
        self.title = title
        self.text_content = ""
        self.images = []
        self.embedding = []

    def add_text(self, text):
        self.text_content += text + "\n"

    def add_image(self, image_path, description=""):
        self.images.append({"path": image_path, "description": description})

    def encode(self, encoder):
        """编码文档"""
        text_emb = encoder.encode_text(self.text_content[:200])

        if self.images:
            # 简化: 用文本描述代替图像编码
            img_emb = encoder.encode_text(
                " ".join(img["description"] for img in self.images)
            )
            # 融合
            combined = [(a + b) / 2 for a, b in zip(text_emb, img_emb)]
        else:
            combined = text_emb

        self.embedding = combined
        return combined


class MultimodalRAG(object):
    """多模态 RAG 系统"""

    def __init__(self):
        self.documents = []
        self.encoder = ModalityEncoder(output_dim=64)

    def add_document(self, doc):
        """添加文档"""
        doc.encode(self.encoder)
        self.documents.append(doc)
        print("[MultiRAG] 文档 '{}' 已入库 (embedding dim={})".format(
            doc.title, len(doc.embedding)))

    def search(self, query, query_type="text", top_k=3):
        """检索"""
        # 编码查询
        if query_type == "text":
            query_emb = self.encoder.encode_text(query)
        else:
            query_emb = self.encoder.encode_text(query) # 简化

        # 计算相似度
        scored = []
        for doc in self.documents:
            sim = self._cosine_sim(query_emb, doc.embedding)
            scored.append((sim, doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[:top_k]

    def _cosine_sim(self, v1, v2):
        """余弦相似度"""
        dot = sum(a * b for a, b in zip(v1, v2))
        n1 = math.sqrt(sum(a * a for a in v1))
        n2 = math.sqrt(sum(b * b for b in v2))
        if n1 == 0 or n2 == 0:
            return 0.0
        return dot / (n1 * n2)

    def generate(self, query, retrieved_docs):
        """生成回复"""
        context_text = " ".join(doc.text_content[:100] for _, doc in retrieved_docs)
        has_images = any(doc.images for _, doc in retrieved_docs)

        response = "基于检索到的内容回答:\n"
        response += "相关文档: {}\n".format(
            ", ".join(doc.title for _, doc in retrieved_docs))
        response += "上下文: {}...\n".format(context_text[:100])
        if has_images:
            total_images = sum(len(doc.images) for _, doc in retrieved_docs)
            response += "包含 {} 张相关图片\n".format(total_images)
            response += "回答: 关于 '{}', 根据资料...".format(query)

        return response


# 测试多模态 RAG
rag = MultimodalRAG()

# 创建文档
doc1 = MultimodalDocument("d1", "Python 入门指南")
doc1.add_text("Python 是一种高级编程语言，由 Guido van Rossum 创建。")
doc1.add_image("/img/python-logo.png", "Python 标志 蓝黄色")

doc2 = MultimodalDocument("d2", "深度学习基础")
doc2.add_text("深度学习使用多层神经网络进行特征学习。")
doc2.add_image("/img/nn-arch.png", "神经网络架构图")
doc2.add_image("/img/backprop.png", "反向传播示意图")

doc3 = MultimodalDocument("d3", "RAG 系统设计")
doc3.add_text("RAG 结合检索和生成，用于知识增强问答。")

# 入库
rag.add_document(doc1)
rag.add_document(doc2)
rag.add_document(doc3)

# 检索
print("\n--- 多模态 RAG 检索 ---")
results = rag.search("什么是深度学习？", top_k=2)
for score, doc in results:
    print(" {} (相似度: {:.3f})".format(doc.title, score))

# 生成
print("\n--- 多模态 RAG 生成 ---")
answer = rag.generate("什么是深度学习？", results)
print(answer)


# ============================================================
# 九、生产化实践
# ============================================================

print("\n" + "=" * 60)
print("九、生产化实践")
print("=" * 60)

print("""
多模态系统生产化挑战:

1. 性能
- 图像/视频处理 CPU 密集 → GPU 加速
- 大文件传输 → 分块传输 + CDN
- 实时语音 → 流式处理

2. 存储
- 媒体文件存储 → 对象存储 (S3/OSS)
- 向量索引 → 专用向量数据库
- 元数据 → 关系型数据库

3. 延迟优化
- 模型推理: 量化 + 批处理
- 网络传输: 压缩 + CDN
- 缓存: 热点图片/常见问题

4. 成本控制
- 图像处理按需调用 GPU
- 音频转写用小模型预筛
- 视频分析抽帧而非全量

5. 错误处理
- 文件格式不兼容
- 模型推理超时
- 低质量输入处理
""")


class MultimodalPipeline(object):
    """多模态处理流水线"""

    def __init__(self):
        self.text_encoder = TextEncoder(dim=256)
        self.image_processor = ImageProcessor(patch_size=32, image_size=224)
        self.audio_processor = AudioProcessor()
        self.video_processor = VideoProcessor(fps=10)
        self.metrics = {
            "total_requests": 0,
            "by_modality": defaultdict(int),
            "avg_latency": defaultdict(float),
            "errors": defaultdict(int)
        }

    def process(self, input_data, modality="text"):
        """统一处理入口"""
        start_time = time.time()
        self.metrics["total_requests"] += 1
        self.metrics["by_modality"][modality] += 1

        try:
            if modality == "text":
                result = self.text_encoder.encode(input_data)
            elif modality == "image":
                result = self.image_processor.encode(input_data)
            elif modality == "audio":
                result = self.audio_processor.speech_to_text(input_data)
            elif modality == "video":
                result = self.video_processor.encode_video(input_data)
            else:
                result = {"error": "不支持的模态: " + modality}

            elapsed = time.time() - start_time
            self._update_latency(modality, elapsed)
            return result

        except Exception as e:
            self.metrics["errors"][modality] += 1
            return {"error": str(e)}

    def _update_latency(self, modality, elapsed):
        """更新延迟统计"""
        current = self.metrics["avg_latency"][modality]
        count = self.metrics["by_modality"][modality]
        self.metrics["avg_latency"][modality] = (
            (current * (count - 1) + elapsed) / count
        )

    def get_metrics(self):
        """获取监控指标"""
        return {
            "total_requests": self.metrics["total_requests"],
            "by_modality": dict(self.metrics["by_modality"]),
            "avg_latency": dict(self.metrics["avg_latency"]),
            "errors": dict(self.metrics["errors"])
        }


# 测试流水线
pipeline = MultimodalPipeline()

# 处理各模态
pipeline.process("什么是 AI？", modality="text")
pipeline.process("什么是 Python？", modality="text")
pipeline.process(processor.simulate_image(seed=1), modality="image")
pipeline.process(audio_proc.simulate_audio(), modality="audio")

print("\n--- 流水线指标 ---")
metrics = pipeline.get_metrics()
print("总请求数: {}".format(metrics["total_requests"]))
print("按模态: {}".format(metrics["by_modality"]))
print("平均延迟: {}s".format(
    {k: round(v, 4) for k, v in metrics["avg_latency"].items()}))


# ============================================================
# 十、最佳实践总结
# ============================================================

print("\n" + "=" * 60)
print("十、最佳实践总结")
print("=" * 60)

print("""
多模态系统设计原则:

1. 统一表示
- 不同模态映射到统一语义空间
- 跨模态对齐 (CLIP 模型)
- 统一接口处理多种输入

2. 模态解耦
- 每个模态独立编码器
- 按需加载 (不用的模态不加载)
- 独立扩展和升级

3. 融合策略
- 简单: 拼接 / 加权求和
- 强大: Cross-Attention
- 动态: 按输入内容自适应权重

4. 性能优化
- GPU 加速图像/视频处理
- 流式处理实时音频
- 缓存高频查询
- 量化减小模型体积

5. 用户体验
- 自然的多模态交互
- 即时反馈 (流式输出)
- 错误优雅降级
- 无障碍支持

常见问题与解决方案:
┌────────────────┬──────────────────────────────────┐
│ 问题 │ 解决方案 │
├────────────────┼──────────────────────────────────┤
│ 图像质量差 │ 预处理增强 + 多模型验证 │
│ 音频噪声大 │ 降噪前处理 + VAD 检测 │
│ 视频太长 │ 抽帧 + 关键帧检测 │
│ 跨模态不对齐 │ CLIP 对齐 + 微调 │
│ 推理太慢 │ 量化 + 蒸馏 + 批处理 │
│ 内存不够 │ 流式处理 + 分块 │
│ 多语言支持 │ 多语言编码器 + 翻译桥接 │
└────────────────┴──────────────────────────────────┘

技术选型:
- 图像编码: ViT / CLIP / BLIP-2
- 语音识别: Whisper / Wav2Vec2
- 语音合成: VITS / Bark
- 图像生成: Stable Diffusion / DALL-E
- 视频理解: Video-LLaVA / LLaMA-VID
- 多模态LLM: GPT-4o / Qwen-VL / LLaVA

学习路线:
入门: 理解多模态概念 → 单模态处理 (文本/图像)
进阶: 跨模态对齐 → 融合策略 → 多模态对话
应用: 多模态 RAG → 生产化 → 性能优化
高级: 自定义多模态模型 → 实时流式系统

推荐资源:
CLIP: https://github.com/openai/CLIP
LLaVA: https://github.com/haotian-liu/LLaVA
Whisper: https://github.com/openai/whisper
BLIP-2: https://github.com/salesforce/LAVIS
Qwen-VL: https://github.com/QwenLM/Qwen-VL
Stable Diffusion: https://github.com/CompVis/stable-diffusion
""")

print("=" * 60)
print("多模态对话系统完整学习指南 - 全部内容执行完毕！")
print("=" * 60)
