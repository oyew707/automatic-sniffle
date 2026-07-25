"""
-------------------------------------------------------
Recommendation Engine
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
import os
from uuid import UUID
from app.db.repository.song_repo import get_all_embeddings
from app.utils.logger import get_logger
import torch
from torch.distributions import Gumbel
import torchaudio
from transformers import Pipeline, Wav2Vec2FeatureExtractor, AutoModel

# Constants
random_noise = Gumbel(torch.tensor(0.0), torch.tensor(1.0))
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
DTYPE = torch.float32
DEVICE = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else ("mps" if torch.backends.mps.is_available() else "cpu")
)
logger.info(f"Using device: {DEVICE}")
MERT_MODEL = "./app/models/audio_embedding_smaller/"
BATCH_SIZE = 1


class MERTAudioEmbeddingPipeline(Pipeline):
    """
    -------------------------------------------------------
    MERT Audio Embedding Pipeline
    -------------------------------------------------------
    """

    def _sanitize_parameters(self, **kwargs):
        """
        -------------------------------------------------------
        Sanitizes the parameters for the MERT pipeline
        -------------------------------------------------------
        Parameters:
            kwargs - The keyword arguments to sanitize (dict)
        Returns:
            preprocessor_params - The preprocessor parameters (dict)
            forward_params - The forward parameters (dict)
            postprocessor_params - The postprocessor parameters (dict)
        -------------------------------------------------------
        """
        return {}, {}, {}

    def preprocess(self, audio_path: str):
        """
        -------------------------------------------------------
        Preprocesses the audio input for the MERT model
        -------------------------------------------------------
        Parameters:
            audio - audio input (str or bytes)
        Returns:
            processed_audio - preprocessed audio input (torch.Tensor)
        -------------------------------------------------------
        """
        waveform, sample_rate = torchaudio.load(audio_path)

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
        Forward pass through the MERT model
        -------------------------------------------------------
        Parameters:
            model_inputs - preprocessed audio input (torch.Tensor)
        Returns:
            model_outputs - model outputs (torch.Tensor)
        -------------------------------------------------------
        """
        model_dtype = next(self.model.parameters()).dtype
        model_inputs = {k: v.to(self.device).to(model_dtype) for k, v in model_inputs.items()}

        with torch.no_grad():
            model_outputs = self.model(**model_inputs, output_hidden_states=True)

        return model_outputs

    def postprocess(self, model_outputs):
        """
        -------------------------------------------------------
        Postprocesses the model outputs to obtain the audio embeddings
        -------------------------------------------------------
        Parameters:
            model_outputs - model outputs (torch.Tensor)
        Returns:
            time_features - time features (torch.Tensor)
        -------------------------------------------------------
        """
        all_hidden_states = torch.stack(model_outputs.hidden_states)
        embeddings = all_hidden_states.mean(dim=0)
        time_features = torch.mean(embeddings, dim=1).squeeze(0)
        return time_features.cpu().detach().numpy()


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
        audio_path.endswith((".wav", ".mp3", ".flac")) for audio_path in audio_path
    ), "Audio files must be in .wav, .mp3 or .flac format"
    assert all(
        os.path.exists(audio_path) for audio_path in audio_path
    ), f"One or more audio files do not exist"

    processor = Wav2Vec2FeatureExtractor.from_pretrained(
        MERT_MODEL,
        local_files_only=True,
        trust_remote_code=True,
        low_cpu_mem_usage=True,
        dtype=DTYPE,
    )
    # Load the Wav2Vec2 Model
    feature_extractor = AutoModel.from_pretrained(
        MERT_MODEL,
        local_files_only=True,
        trust_remote_code=True,
        low_cpu_mem_usage=True,
        dtype=DTYPE,
    ).to(DEVICE)
    feature_extractor.eval()  # Set the model to evaluation mode
    pipe = MERTAudioEmbeddingPipeline(
        model=feature_extractor, feature_extractor=processor, device=DEVICE, dtype=DTYPE
    )

    logger.debug(f"Generating audio embeddings for audio file: {audio_path}")
    embeddings = pipe(audio_path, return_tensors=True, batch_size=BATCH_SIZE)
    return list(embeddings)


def content_based_recommendation(
    song_ids: list[str | UUID], top_k: int = 5, prev_sessions: list[str | UUID] = []
) -> list[tuple[str, float]]:
    """
    -------------------------------------------------------
    Generates content-based recommendations based on the audio embedding.
    -------------------------------------------------------
    Parameters:
       song_ids - The IDs of the songs for which to generate recommendations (list[str] | list[UUID])
       top_k - The number of recommendations to return (int, default: 5)
       prev_sessions - The IDs of the songs from previous sessions (list[str | UUID], default: [])
    Returns:
         recommendations - The recommended songs and their similarity scores (list[tuple[str, float]])
    -------------------------------------------------------
    """
    assert len(song_ids) > 0, "Please provide at least one song ID for recommendations"

    # Get all song embeddings from the database
    logger.info(f"Fetching all song embeddings from the database for recommendation")
    all_song_embeddings = get_all_embeddings()
    logger.debug(f"Fetched {len(all_song_embeddings)} song embeddings from the database")

    # Generate the Key, Query and Value embeddings for the input song_ids
    query_embeddings, query_ids = [], []
    prev_embeddings, prev_ids = [], []
    key_embeddings, value_ids = [], []
    logger.debug(f"Processing {len(all_song_embeddings)} song embeddings")
    for embeding_dict in all_song_embeddings:
        song_id = embeding_dict["song_id"]
        embedding = embeding_dict["vector"]
        if str(song_id) in song_ids:
            logger.debug(f"Adding embedding for song ID {song_id} to query embeddings")
            query_embeddings.append(embedding)
            query_ids.append(song_id)
        else:
            key_embeddings.append(embedding)
            value_ids.append(song_id)
            # Check if the song_id is in the previous sessions and add it to the prev_embeddings and prev_ids lists
            # It is also in value so it can be recommended again if it is similar to the query embeddings
            if str(song_id) in prev_sessions:
                prev_embeddings.append(embedding)
                prev_ids.append(song_id)

    assert len(query_embeddings) > 0, "No embeddings found for the provided song IDs"
    assert (
        len(key_embeddings) > 0
    ), "No embeddings found for other songs in the database"
    logger.info(
        f"Generating recommendations for {len(query_embeddings)} query embeddings and {len(key_embeddings)} key embeddings"
    )
    query_embeddings = torch.tensor(query_embeddings, dtype=DTYPE) * 0.8
    if len(prev_embeddings) > 0:
        prev_embeddings = torch.tensor(prev_embeddings, dtype=DTYPE) * 0.2
        query_embeddings = torch.cat((query_embeddings, prev_embeddings), dim=0)
    key_embeddings = torch.tensor(key_embeddings, dtype=DTYPE)

    # Compute Cross Attention Scores
    with torch.no_grad():
        attn = torch.matmul(query_embeddings, key_embeddings.T) / torch.sqrt(
            torch.tensor(query_embeddings.shape[-1], dtype=DTYPE)
        )
        attention_scores = attn.mean(dim=0)

    # Add random noise to the attention scores to introduce stochasticity
    new_attention_scores = torch.softmax(
        attention_scores, dim=-1
    ) + random_noise.sample(attention_scores.shape).to(DEVICE)

    # Compute the top_k recommendations based on the attention scores
    top_k_scores, top_k_indices = torch.topk(
        new_attention_scores, k=min(top_k, len(value_ids)), dim=-1
    )
    top_k_song_ids = [str(value_ids[i.item()]) for i in top_k_indices]

    logger.info(f"Generated recommendations for {len(top_k_song_ids)} songs")
    return top_k_song_ids, top_k_scores.tolist()
