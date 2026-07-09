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

from app.utils.logger import get_logger
import torch
import torchaudio
from transformers import Pipeline, Wav2Vec2FeatureExtractor, AutoModel

# Constants
logger = get_logger(__name__, "info")
DTYPE = torch.float32
DEVICE = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else ("mps" if torch.backends.mps.is_available() else "cpu")
)
logger.info(f"Using device: {DEVICE}")
MERT_MODEL = "./app/models/audio_embedding/"
BATCH_SIZE = 4
processor = Wav2Vec2FeatureExtractor.from_pretrained(MERT_MODEL, local_files_only=True, trust_remote_code=True).to(DEVICE)
# Load the Wav2Vec2 Model
feature_extractor = AutoModel.from_pretrained(MERT_MODEL, local_files_only=True, trust_remote_code=True).to(DEVICE)
feature_extractor.eval()  # Set the model to evaluation mode
processor.eval()  # Set the processor to evaluation mode

pipe = MERTAudioEmbeddingPipeline(model=feature_extractor, feature_extractor=processor, device=DEVICE, dtype=DTYPE)


class MERTAudioEmbeddingPipeline(Pipeline):
    """
    -------------------------------------------------------
    MERT Audio Embedding Pipeline
    -------------------------------------------------------
    """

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

        model_inputs = {k: v.to(self.device) for k, v in model_inputs.items()}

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
        return time_features
    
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
        audio_path.endswith((".wav", ".mp3", ".flac"))
        for audio_path in audio_path
    ), "Audio files must be in .wav, .mp3 or .flac format"
    assert all(
        os.path.exists(audio_path) for audio_path in audio_path
    ), f"One or more audio files do not exist"

    logger.debug(f"Generating audio embeddings for audio file: {audio_path}")
    embeddings = pipe(audio_path, return_tensors=True, batch_size=BATCH_SIZE)
    return list(embeddings)