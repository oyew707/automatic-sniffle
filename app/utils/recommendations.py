"""
-------------------------------------------------------
Recommendation Engine
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = \"2026-12-15\"
-------------------------------------------------------
"""

from __future__ import annotations

# Imports
import os
from typing import TYPE_CHECKING, Sequence
from uuid import UUID
import numpy as np
from app.db.repository.song_repo import get_all_embeddings
from app.utils.logger import get_logger

if TYPE_CHECKING:
    import torch

# Constants
logger = get_logger(__name__, "debug")
MERT_MODEL = "./app/models/audio_embedding_smaller/"
BATCH_SIZE = 1


def get_audio_embedding(audio_path: list[str]) -> list[torch.Tensor]:
    """
    -------------------------------------------------------
    Generates audio embeddings from an audio file using a pre-trained MERT model.
    -------------------------------------------------------
    Parameters:
       audio_path - The path to the audio file (list of str)
    Returns:
       embeddings - The generated audio embeddings (list of torch.Tensor)
    -------------------------------------------------------
    """
    assert all(
        path.endswith((".wav", ".mp3", ".flac")) for path in audio_path
    ), "Audio files must be in .wav, .mp3 or .flac format"
    assert all(
        os.path.exists(path) for path in audio_path
    ), "One or more audio files do not exist"

    import torch
    import torchaudio
    from transformers import AutoModel, Pipeline, Wav2Vec2FeatureExtractor

    dtype = torch.float32
    device = torch.device(
        "cuda"
        if torch.cuda.is_available()
        else ("mps" if torch.backends.mps.is_available() else "cpu")
    )
    logger.info(f"Using device: {device}")

    class MERTAudioEmbeddingPipeline(Pipeline):
        """
        -------------------------------------------------------
        MERT Audio Embedding Pipeline
        -------------------------------------------------------
        """

        def _sanitize_parameters(self, **kwargs):
            """
            -------------------------------------------------------
            Sanitize parameters helper.
            -------------------------------------------------------
            Parameters:
               **kwargs - kwargs (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            return {}, {}, {}

        def preprocess(self, path: str):
            """
            -------------------------------------------------------
            Preprocess helper.
            -------------------------------------------------------
            Parameters:
               path - path (str)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            waveform, sample_rate = torchaudio.load(path)

            target_sr = self.feature_extractor.sampling_rate
            if sample_rate != target_sr:
                resampler = torchaudio.transforms.Resample(
                    orig_freq=sample_rate, new_freq=target_sr
                )
                waveform = resampler(waveform)

            if waveform.shape[0] > 1:
                waveform = waveform.mean(dim=0, keepdim=True)

            inputs = self.feature_extractor(
                waveform.squeeze().numpy(),
                sampling_rate=target_sr,
                return_tensors="pt",
            )
            return inputs

        def _forward(self, model_inputs):
            """
            -------------------------------------------------------
            Forward helper.
            -------------------------------------------------------
            Parameters:
               model_inputs - model inputs (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            model_dtype = next(self.model.parameters()).dtype
            model_inputs = {
                k: v.to(self.device).to(model_dtype) for k, v in model_inputs.items()
            }

            with torch.no_grad():
                model_outputs = self.model(**model_inputs, output_hidden_states=True)

            return model_outputs

        def postprocess(self, model_outputs):
            """
            -------------------------------------------------------
            Postprocess helper.
            -------------------------------------------------------
            Parameters:
               model_outputs - model outputs (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            all_hidden_states = torch.stack(model_outputs.hidden_states)
            embeddings = all_hidden_states.mean(dim=0)
            time_features = torch.mean(embeddings, dim=1).squeeze(0)
            return time_features.cpu().detach().numpy()

    processor = Wav2Vec2FeatureExtractor.from_pretrained(
        MERT_MODEL,
        local_files_only=True,
        trust_remote_code=True,
        low_cpu_mem_usage=True,
        dtype=dtype,
    )
    feature_extractor = AutoModel.from_pretrained(
        MERT_MODEL,
        local_files_only=True,
        trust_remote_code=True,
        low_cpu_mem_usage=True,
        dtype=dtype,
    ).to(device)
    feature_extractor.eval()
    pipe = MERTAudioEmbeddingPipeline(
        model=feature_extractor, feature_extractor=processor, device=device, dtype=dtype
    )

    logger.debug(f"Generating audio embeddings for audio file: {audio_path}")
    embeddings = pipe(audio_path, return_tensors=True, batch_size=BATCH_SIZE)
    return list(embeddings)


def content_based_recommendation(
    song_ids: list[str | UUID],
    top_k: int = 5,
    prev_sessions: Sequence[str | UUID] = (),
) -> tuple[list[str], list[float]]:
    """
    -------------------------------------------------------
    Generates content-based recommendations based on the audio embedding.
    -------------------------------------------------------
    Parameters:
       song_ids - The IDs of the songs for which to generate recommendations (list[str] | list[UUID])
       top_k - The number of recommendations to return (int, default: 5)
       prev_sessions - The IDs of the songs from previous sessions (Sequence[str | UUID], default: ())
    Returns:
       recommendations - Recommended song IDs and their noisy scores (tuple[list[str], list[float]])
    -------------------------------------------------------
    """
    assert len(song_ids) > 0, "Please provide at least one song ID for recommendations"

    song_id_strs = {str(sid) for sid in song_ids}
    prev_session_strs = {str(sid) for sid in (prev_sessions or ())}

    # Get all song embeddings from the database
    logger.info("Fetching all song embeddings from the database for recommendation")
    all_song_embeddings = get_all_embeddings()
    logger.debug(f"Fetched {len(all_song_embeddings)} song embeddings from the database")

    # Generate the Key, Query and Value embeddings for the input song_ids
    query_embeddings = []
    prev_embeddings = []
    key_embeddings, value_ids = [], []
    logger.debug(f"Processing {len(all_song_embeddings)} song embeddings")
    for embedding_dict in all_song_embeddings:
        song_id = embedding_dict["song_id"]
        embedding = embedding_dict["vector"]
        song_id_str = str(song_id)
        if song_id_str in song_id_strs:
            logger.debug(f"Adding embedding for song ID {song_id} to query embeddings")
            query_embeddings.append(embedding)
        else:
            key_embeddings.append(embedding)
            value_ids.append(song_id)
            if song_id_str in prev_session_strs:
                prev_embeddings.append(embedding)

    assert len(query_embeddings) > 0, "No embeddings found for the provided song IDs"
    assert (
        len(key_embeddings) > 0
    ), "No embeddings found for other songs in the database"
    logger.info(
        f"Generating recommendations for {len(query_embeddings)} query embeddings and {len(key_embeddings)} key embeddings"
    )

    q = np.asarray(query_embeddings, dtype=np.float32) * 0.8
    if prev_embeddings:
        p = np.asarray(prev_embeddings, dtype=np.float32) * 0.2
        q = np.concatenate([q, p], axis=0)
    k = np.asarray(key_embeddings, dtype=np.float32)
    attn = (q @ k.T) / np.sqrt(float(q.shape[-1]))
    attention_scores = attn.mean(axis=0)
    shifted = attention_scores - np.max(attention_scores)
    probs = np.exp(shifted) / np.sum(np.exp(shifted))
    rng = np.random.default_rng()
    gumbel_noise = rng.gumbel(loc=0.0, scale=1.0, size=probs.shape)
    noisy_scores = probs + gumbel_noise
    k_count = max(0, min(top_k, len(value_ids)))
    top_indices = np.argsort(noisy_scores)[::-1][:k_count]
    top_k_song_ids = [str(value_ids[int(i)]) for i in top_indices]

    logger.info(f"Generated recommendations for {len(top_k_song_ids)} songs")
    return top_k_song_ids, [float(noisy_scores[int(i)]) for i in top_indices]
