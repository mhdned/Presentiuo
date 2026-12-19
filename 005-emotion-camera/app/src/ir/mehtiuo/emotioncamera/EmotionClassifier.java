package ir.mehtiuo.emotioncamera;

import android.content.res.AssetManager;
import android.graphics.Bitmap;
import android.util.Log;

import org.tensorflow.lite.Interpreter;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/**
 * Runs the bundled mini_XCEPTION facial-emotion model (FER2013, 7 classes)
 * with TensorFlow Lite. Everything happens on-device; nothing is sent anywhere.
 *
 * Input : 64x64 grayscale face, normalized to [-1, 1] with (p / 255 - 0.5) * 2.
 * Output: 7 probabilities in the order of LABELS_FA.
 */
public class EmotionClassifier implements AutoCloseable {
    private static final String TAG = "EmotionCamera";
    public static final int INPUT_SIZE = 64;
    public static final int NUM_CLASSES = 7;

    // Model order: angry, disgust, fear, happy, sad, surprise, neutral
    public static final String[] LABELS_FA = {
            "عصبانی",
            "منزجر",
            "ترسیده",
            "خوشحال",
            "غمگین",
            "شگفت‌زده",
            "خنثی"
    };

    private final Interpreter interpreter;
    private final float[][][][] input = new float[1][INPUT_SIZE][INPUT_SIZE][1];
    private final float[][] output = new float[1][NUM_CLASSES];

    public EmotionClassifier(AssetManager assets) throws IOException {
        byte[] model = readAsset(assets, "emotion_model.tflite");
        ByteBuffer buffer = ByteBuffer.allocateDirect(model.length).order(ByteOrder.nativeOrder());
        buffer.put(model);
        buffer.rewind();
        Interpreter.Options options = new Interpreter.Options();
        options.setNumThreads(2);
        interpreter = new Interpreter(buffer, options);
    }

    private static byte[] readAsset(AssetManager assets, String name) throws IOException {
        try (InputStream in = assets.open(name);
             ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] chunk = new byte[8192];
            int n;
            while ((n = in.read(chunk)) > 0) out.write(chunk, 0, n);
            return out.toByteArray();
        }
    }

    /**
     * @param face 64x64 grayscale bitmap
     * @return 7 probabilities (sum ~1), or null on failure
     */
    public float[] classify(Bitmap face) {
        if (face == null || face.getWidth() != INPUT_SIZE || face.getHeight() != INPUT_SIZE) {
            return null;
        }
        int[] pixels = new int[INPUT_SIZE * INPUT_SIZE];
        face.getPixels(pixels, 0, INPUT_SIZE, 0, 0, INPUT_SIZE, INPUT_SIZE);
        for (int y = 0; y < INPUT_SIZE; y++) {
            for (int x = 0; x < INPUT_SIZE; x++) {
                int color = pixels[y * INPUT_SIZE + x];
                int gray = (color >> 8) & 0xFF; // grayscale bitmap: R == G == B
                input[0][y][x][0] = (gray - 127.5f) / 127.5f;
            }
        }
        try {
            interpreter.run(input, output);
        } catch (Throwable t) {
            Log.e(TAG, "TFLite inference failed", t);
            return null;
        }
        float[] probs = new float[NUM_CLASSES];
        float sum = 0f;
        for (int i = 0; i < NUM_CLASSES; i++) {
            float v = output[0][i];
            if (v < 0f) v = 0f;
            probs[i] = v;
            sum += v;
        }
        if (sum < 1e-6f) return null;
        // The exported model already ends in softmax; this only guards tiny drift.
        if (Math.abs(sum - 1f) > 0.01f) {
            for (int i = 0; i < NUM_CLASSES; i++) probs[i] /= sum;
        }
        return probs;
    }

    @Override
    public void close() {
        try {
            interpreter.close();
        } catch (Throwable ignored) {
        }
    }
}
