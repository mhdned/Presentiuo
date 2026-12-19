package ir.mehtiuo.emotioncamera;

import android.graphics.RectF;

/** One detected face and the emotion predicted for it. */
public class Detection {
    /** Face box in normalized coordinates (0..1) of the analyzed image. */
    public final RectF rect;
    /** Index in EmotionClassifier.LABELS_FA. */
    public final int emotion;
    public final float confidence;

    public Detection(RectF rect, int emotion, float confidence) {
        this.rect = rect;
        this.emotion = emotion;
        this.confidence = confidence;
    }
}
