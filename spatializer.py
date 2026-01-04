import numpy as np
import librosa
import soundfile as sf
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import matplotlib.pyplot as plt


def spatialize(file_paths: list[str]) -> tuple[str, str]:
    """
    Recibe una lista de archivos mono
    Devuelve la ruta del archivo estéreo final y la ruta de la gráfica
    """
    sr_target = 44100
    signals = []
    for file in file_paths:
        y, sr = librosa.load(file, sr=sr_target, mono=True)
        signals.append(y)

    # Homogeneizar duración
    min_len = min(len(s) for s in signals)
    signals = [s[:min_len] for s in signals]

    # Extraer features
    features = []
    for y in signals:
        rms = np.mean(librosa.feature.rms(y=y))
        centroid = np.mean(librosa.feature.spectral_centroid(y=y, sr=sr_target))
        bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=y, sr=sr_target))
        zcr = np.mean(librosa.feature.zero_crossing_rate(y))
        onset = np.mean(librosa.onset.onset_strength(y=y, sr=sr_target))
        low_energy = np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr_target, roll_percent=0.15))
        high_energy = np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr_target, roll_percent=0.85))
        features.append([rms, centroid, bandwidth, zcr, onset, low_energy, high_energy])

    features = np.array(features)

    # Normalización + clustering
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    n_clusters = min(3, len(signals))
    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    clusters = kmeans.fit_predict(features_scaled)

    # Clasificación de roles tipo cine
    roles = []
    centroid_centroids = kmeans.cluster_centers_[:, 1]
    order = np.argsort(centroid_centroids)
    role_map = {order[0]: "fondo"}
    if len(order) > 1: role_map[order[1]] = "medio"
    if len(order) > 2: role_map[order[2]] = "movil"
    for c in clusters:
        roles.append(role_map[c])

    # Funciones de paneo
    def stereo_pan(signal, pan):
        left = signal * np.cos(pan * np.pi / 2)
        right = signal * np.sin(pan * np.pi / 2)
        return np.vstack([left, right])

    def auto_pan(signal, sr, max_pan=0.6):
        t = np.linspace(0, len(signal) / sr, len(signal))
        pan_curve = 0.5 + max_pan * np.sin(2 * np.pi * 0.05 * t)
        left = signal * np.cos(pan_curve * np.pi / 2)
        right = signal * np.sin(pan_curve * np.pi / 2)
        return np.vstack([left, right])

    # Aplicar paneo
    stereo_tracks = []
    for y, role in zip(signals, roles):
        if role == "fondo":
            pan = 0.5
            stereo = stereo_pan(y, pan)
            stereo[0] *= 0.95
            stereo[1] *= 1.05
        elif role == "medio":
            pan = 0.3 if np.mean(y) > 0 else 0.7
            stereo = stereo_pan(y, pan)
        else:
            stereo = auto_pan(y, sr_target)
        stereo_tracks.append(stereo)

    # Mezcla final
    mix = np.zeros_like(stereo_tracks[0])
    for st in stereo_tracks:
        mix += st
    max_val = np.max(np.abs(mix))
    if max_val > 0:
        mix /= max_val
    mix = mix.T

    # Guardar audio
    output_file = "output_stereo.wav"
    sf.write(output_file, mix, sr_target)

    # Guardar gráfica
    def plot_stereo_wave(mix, sr, output_img="stereo_wave.png"):
        plt.figure(figsize=(10, 4))
        t = np.linspace(0, len(mix) / sr, len(mix))
        plt.plot(t, mix[:, 0], color='blue', label='L')
        plt.plot(t, mix[:, 1], color='red', label='R')
        plt.xlabel("Tiempo (s)")
        plt.ylabel("Amplitud")
        plt.title("Forma de onda estéreo")
        plt.legend()
        plt.tight_layout()
        plt.savefig(output_img)
        plt.close()
        return output_img

    output_img = plot_stereo_wave(mix, sr_target)

    return output_file, output_img
