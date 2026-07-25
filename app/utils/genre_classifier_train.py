"""
-------------------------------------------------------
Trains a Genre Classifier model using the FMA dataset and saves the trained model to disk.
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
from datetime import datetime
import os
import torch
import torchaudio
import pandas as pd
import numpy as np
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from transformers import Wav2Vec2FeatureExtractor, AutoModel
from sklearn.preprocessing import MultiLabelBinarizer
from app.utils.logger import get_logger
import ast
import joblib
from tqdm import tqdm
import diskcache as dc

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
num_cpus = os.cpu_count()
DEVICE = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else ("mps" if torch.backends.mps.is_available() else "cpu")
)
logger.info(f"Using device: {DEVICE}")
MERT_MODEL = "./app/models/audio_embedding/"
CLASSIFIER_MODEL = "./app/models/genre_classifier/"
BATCH_SIZE = 64
EPOCHS = 30
LEARNING_RATE = 1e-4
DTYPE = torch.float32
SEED = 42
FEATURE_CACHE_DIR = "./tmp/cache/audio_features"
feature_cache = dc.Cache(FEATURE_CACHE_DIR, size_limit=int(10e9))

# Load the Wav2Vec2 Preprocessor
torch.manual_seed(SEED)
processor = Wav2Vec2FeatureExtractor.from_pretrained(MERT_MODEL, local_files_only=True, trust_remote_code=True)
# Load the Wav2Vec2 Model
feature_extractor = AutoModel.from_pretrained(MERT_MODEL, local_files_only=True, trust_remote_code=True).to(DEVICE)
feature_extractor.eval()  # Set the model to evaluation mode


class AudioDataset(Dataset):
    """
    -------------------------------------------------------
    Custom Dataset class for loading audio files and their corresponding labels.
    -------------------------------------------------------
    """

    def __init__(self, dataset_path: str):
        """
        -------------------------------------------------------
        Initializes the AudioDataset with the provided CSV file containing audio paths and labels.
        -------------------------------------------------------
        Parameters:
              dataset_path - Path to the dataset directory (str)
        -------------------------------------------------------
        """
        assert os.path.exists(
            dataset_path
        ), f"Dataset path {dataset_path} does not exist."
        med_audio_path = os.path.join(dataset_path, "fma_medium", "fma_medium")
        small_audio_path = os.path.join(dataset_path, "fma_small", "fma_small")
        assert os.path.exists(
            med_audio_path
        ), f"Medium audio path {med_audio_path} does not exist."
        assert os.path.exists(
            small_audio_path
        ), f"Small audio path {small_audio_path} does not exist."

        # Read the CSV file containing metadata and labels
        self.data = pd.read_csv(
            os.path.join(dataset_path, "fma_metadata/tracks.csv"), index_col=0
        )
        self.data = self.data[["track.7", "track.8"]]
        self.data.columns = self.data.iloc[
            0
        ]  # Set the first row as column headers, this is a muli level dataset
        self.data = self.data.iloc[2:]  # Select only genres
        self.data.reset_index(drop=False, inplace=True, names="track_id")
        med_file_path = self.data["track_id"].map(
            lambda x: get_audio_path(med_audio_path, x)
        )
        small_file_path = self.data["track_id"].map(
            lambda x: get_audio_path(small_audio_path, x)
        )
        self.data["file_path"] = med_file_path.combine_first(small_file_path)
        self.data.dropna(
            subset=["file_path"], inplace=True
        )  # Drop rows where file_path is NaN

        # Initialize the MultiLabelBinarizer for genre labels
        self.mlb = MultiLabelBinarizer()
        self.data["genres"] = self.data["genres"].apply(lambda x: ast.literal_eval(x))
        self.target = pd.DataFrame(
            self.mlb.fit_transform(self.data["genres"]), columns=self.mlb.classes_
        )

    def __len__(self) -> int:
        """
        -------------------------------------------------------
        Returns the number of samples in the dataset.
        -------------------------------------------------------
        Returns:
           length - The number of samples in the dataset (int)
        -------------------------------------------------------
        """
        return len(self.data)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        """
        -------------------------------------------------------
        Retrieves the features and labels for a given index in the dataset.
        -------------------------------------------------------
        Parameters:
           idx - Index of the sample to retrieve (int)
        Returns:
           features - Extracted features for the sample (torch.Tensor)
           labels - Labels for the sample (torch.Tensor)
        -------------------------------------------------------
        """
        try:
            audio_path = self.data.iloc[idx]["file_path"]
            labels = self.target.iloc[idx].values.astype(np.float32)
            features = feature_extraction(audio_path)
        except Exception as e:
            logger.error(f"Error occurred while processing sample at index {idx}: {e}")
            features = torch.zeros(feature_extractor.config.hidden_size, dtype=DTYPE)
        return torch.tensor(features, dtype=DTYPE), torch.tensor(
            labels, dtype=DTYPE
        )


class GenreClassifier(nn.Module):
    """
    -------------------------------------------------------
    A simple feedforward neural network for genre classification.
    -------------------------------------------------------
    """

    def __init__(
        self, input_dim: int, output_dim: int, genre_labeler: MultiLabelBinarizer
    ):
        """
        -------------------------------------------------------
        Initializes the GenreClassifier model with the specified input and output dimensions.
        -------------------------------------------------------
        Parameters:
           input_dim - Dimension of the input features (int)
           output_dim - Number of output classes (int)
           genre_labeler - MultiLabelBinarizer for genre labels
        -------------------------------------------------------
        """
        super(GenreClassifier, self).__init__()
        self.labeler = genre_labeler
        self.network = nn.Sequential(
            nn.Linear(input_dim, 512),
            nn.BatchNorm1d(512),
            nn.SiLU(),
            nn.Dropout(0.3),
            nn.Linear(512, 256),
            nn.BatchNorm1d(256),
            nn.SiLU(),
            nn.Dropout(0.3),
            nn.Linear(256, output_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        -------------------------------------------------------
        Defines the forward pass of the model.
        -------------------------------------------------------
        Parameters:
           x - Input tensor (torch.Tensor)
        Returns:
           out - Output tensor after passing through the network (torch.Tensor)
        -------------------------------------------------------
        """
        out = self.network(x)
        return out

    def predict(
        self, x: torch.Tensor, threshold: float = 0.5
    ) -> tuple[torch.Tensor, list[str]]:
        """
        -------------------------------------------------------
        Predicts the output for the given input tensor.
        -------------------------------------------------------
        Parameters:
            x - Input tensor (torch.Tensor)
            threshold - Threshold for multi-label classification (float, default=0.5)
        Returns:
            predictions - Predicted output tensor (torch.Tensor)
            classes - Predicted classes after applying the threshold (list)
        -------------------------------------------------------
        """
        self.eval()  # Set the model to evaluation mode
        with torch.no_grad():
            predictions = self.forward(x)
            predictions = torch.sigmoid(
                predictions
            )  # Apply sigmoid for multi-label classification
        classes = self.labeler.inverse_transform(
            (predictions.cpu().numpy() > threshold).astype(int)
        )
        return predictions, classes

    def save_model(self) -> tuple[str, str]:
        """
        -------------------------------------------------------
        Saves the model's state dictionary to the specified path.
        -------------------------------------------------------
        Returns:
           classifer_ - Path to the saved classifier (str)
           labeler_ - Path to the saved labeler (str)
        -------------------------------------------------------
        """
        classifer_ = os.path.join(
            CLASSIFIER_MODEL,
            f"genre_classifier_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.pkl",
        )
        labeler_ = os.path.join(CLASSIFIER_MODEL, "labeler.joblib")
        checkpoint = {
            "model_state_dict": self.state_dict(),
            "labeler_classes": self.labeler.classes_,
            "input_dim": self.network[0].in_features,
            "output_dim": self.network[-1].out_features,
        }
        torch.save(checkpoint, classifer_)
        joblib.dump(self.labeler, labeler_)
        logger.info(f"Model saved to {classifer_}")
        return classifer_, labeler_

    @classmethod
    def load_model(cls, model_path: str = None):
        """
        -------------------------------------------------------
        Loads the model's state dictionary from the specified path.
        -------------------------------------------------------
        Parameters:
           model_path - Path to the saved model (str)
        -------------------------------------------------------
        """
        if model_path is None:
            files = [
                fp
                for fp in os.listdir(CLASSIFIER_MODEL)
                if fp.startswith("genre_classifier")
            ]
            if files:
                model_path = max(
                    [os.path.join(CLASSIFIER_MODEL, fp) for fp in files],
                    key=os.path.getctime,
                )
        if model_path is None:
            logger.error("No saved model found.")
            return
        checkpoint = torch.load(model_path, map_location=DEVICE)
        logger.info(f"Model loaded from {model_path}")

        labeler = joblib.load(os.path.join(CLASSIFIER_MODEL, "labeler.joblib"))
        model = cls(
            input_dim=checkpoint["input_dim"],
            output_dim=checkpoint["output_dim"],
            genre_labeler=labeler,
        ).to(DEVICE)
        model.load_state_dict(checkpoint["model_state_dict"])
        return model


def get_audio_path(dataset_path: str, track_id: int | str) -> str | None:
    """
    -------------------------------------------------------
    Gets the audio file path for a given track ID from the dataset.
    Source:
    https://github.com/mdeff/fma/blob/master/utils.py
    -------------------------------------------------------
    Parameters:
       dataset_path - Path to the dataset CSV file (str)
       track_id - Track ID for which to get the audio path (int)
    Returns:
       audio_path - Path to the audio file (str)
    -------------------------------------------------------
    """

    tid_str = "{:06d}".format(int(track_id))
    path = os.path.join(dataset_path, tid_str[:3], tid_str + ".mp3")
    if not os.path.exists(path):
        logger.debug(f"Audio file {path} does not exist.")
        return None
    return path


@feature_cache.memoize()
def feature_extraction(audio_path: str) -> torch.Tensor:
    """
    -------------------------------------------------------
    Extracts features from an audio file using the Wav2Vec2 model.
    -------------------------------------------------------
    Parameters:
       audio_path - Path to the audio file (str)
    Returns:
         time_features - Extracted time features (torch.Tensor)
    -------------------------------------------------------
    """
    # Load the audio file
    logger.debug(f"Loading audio file: {audio_path}")
    waveform, sample_rate = torchaudio.load(audio_path)

    # Resample if necessary
    if sample_rate != processor.sampling_rate:
        logger.debug(
            f"Resampling audio from {sample_rate} Hz to {processor.sampling_rate} Hz"
        )
        resampler = torchaudio.transforms.Resample(
            orig_freq=sample_rate, new_freq=processor.sampling_rate
        )
        waveform = resampler(waveform)

    if waveform.shape[0] > 1:
        waveform = waveform.mean(dim=0, keepdim=True)
    # Extract features
    inputs = processor(
        waveform.squeeze().numpy(),
        sampling_rate=processor.sampling_rate,
        return_tensors="pt",
    )
    inputs = {key: value.to(DEVICE) for key, value in inputs.items()}

    with torch.no_grad():
        logger.debug("Extracting hidden states from the model")
        hidden_states = feature_extractor(
            **inputs, output_hidden_states=True
        ).hidden_states[17:25]
        features = torch.mean(
            torch.stack(hidden_states), dim=0
        )  # Mean pooling of the last hidden states

        time_features = torch.mean(features, dim=1).squeeze(
            0
        )  # Mean pooling over time dimension

    return time_features.cpu().detach().numpy()  # Move to CPU and convert to numpy


def train_genre_classifier(dataset_path):
    """
    -------------------------------------------------------
    Trains a Genre Classifier model using the provided dataset and saves the trained model to disk.
    -------------------------------------------------------
    Parameters:
       dataset_path - Path to the dataset directory (str)
    Returns:
       model - Trained GenreClassifier model (GenreClassifier)
       model_path - Path where the trained model is saved (str)
       labeler_path - Path where the trained labeler is saved (str)
    -------------------------------------------------------
    """
    logger.info(f"Loading dataset from {dataset_path}")
    dataset = AudioDataset(dataset_path)
    dataloader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=int(num_cpus * 3/4),
        pin_memory=True,
        persistent_workers=True,
    )

    # Define the input and output dimensions for the GenreClassifier model
    input_dim = feature_extractor.config.hidden_size
    output_dim = len(dataset.mlb.classes_)

    # Imbalance handling: Compute class weights for the loss function
    class_counts = np.sum(dataset.target.values, axis=0)
    total_samples = len(dataset)
    negative_counts = total_samples - class_counts
    class_weights = (negative_counts + 1e-6) / (
        class_counts + 1e-6
    )  # Avoid division by zero
    class_weights_tensor = torch.tensor(class_weights, dtype=DTYPE).to(DEVICE)

    # Define the model, loss function, and optimizer
    model = GenreClassifier(
        input_dim=input_dim, output_dim=output_dim, genre_labeler=dataset.mlb
    ).to(DEVICE)
    criterion = nn.BCEWithLogitsLoss(pos_weight=class_weights_tensor)
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)

    logger.info(
        f"Starting training for {EPOCHS} epochs with batch size {BATCH_SIZE} and learning rate {LEARNING_RATE}."
    )
    for epoch in tqdm(range(EPOCHS), desc=f"Training Epochs", unit="epoch"):
        model.train()
        epoch_loss = 0.0
        for _, (features, labels) in tqdm(
            enumerate(dataloader), desc=f"Epoch {epoch + 1}/{EPOCHS}", unit="batch"
        ):
            features, labels = features.to(DEVICE), labels.to(DEVICE)

            # Forward pass
            optimizer.zero_grad()
            outputs = model(features)

            # Compute the loss
            loss = criterion(outputs, labels)
            # Backward pass and optimization
            loss.backward()
            optimizer.step()

            epoch_loss += loss.item()

        avg_epoch_loss = epoch_loss / len(dataloader)
        logger.info(f"Epoch [{epoch + 1}/{EPOCHS}], Loss: {avg_epoch_loss:.4f}")

    model_path, labeler_path = model.save_model()
    logger.info(
        f"Training completed. Model saved to {model_path} and labeler saved to {labeler_path}."
    )
    return model, model_path, labeler_path
