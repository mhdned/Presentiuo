package ir.mehtiuo.emotioncamera;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.util.AttributeSet;
import android.view.View;

import java.util.ArrayList;
import java.util.List;

/**
 * Transparent view drawn over the camera preview. For every detected face it
 * draws a rounded box and, below the face, a pill with an emotion icon and the
 * Persian name of the feeling.
 */
public class OverlayView extends View {
    private static final int[] ICON_RES = {
            R.drawable.emotion_angry,
            R.drawable.emotion_disgust,
            R.drawable.emotion_fear,
            R.drawable.emotion_happy,
            R.drawable.emotion_sad,
            R.drawable.emotion_surprise,
            R.drawable.emotion_neutral
    };
    private static final int[] COLORS = {
            0xFFF0564A, // angry
            0xFF6FBF73, // disgust
            0xFF9B6DD6, // fear
            0xFFFFC83D, // happy
            0xFF5B9BF0, // sad
            0xFFFF8A3D, // surprise
            0xFFA9B4C0  // neutral
    };

    private final Bitmap[] icons = new Bitmap[ICON_RES.length];
    private final List<Detection> detections = new ArrayList<>();
    private final Paint boxPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint fillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint iconPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final float density;

    public OverlayView(Context context) {
        this(context, null);
    }

    public OverlayView(Context context, AttributeSet attrs) {
        super(context, attrs);
        density = context.getResources().getDisplayMetrics().density;
        boxPaint.setStyle(Paint.Style.STROKE);
        boxPaint.setStrokeWidth(3f * density);
        boxPaint.setStrokeJoin(Paint.Join.ROUND);
        boxPaint.setStrokeCap(Paint.Cap.ROUND);
        fillPaint.setStyle(Paint.Style.FILL);
        pillPaint.setStyle(Paint.Style.FILL);
        pillPaint.setColor(0xCC151821);
        textPaint.setColor(0xFFFFFFFF);
        textPaint.setTextSize(15f * density);
        textPaint.setTypeface(Typeface.create("sans-serif", Typeface.BOLD));
        textPaint.setTextAlign(Paint.Align.CENTER);
        for (int i = 0; i < ICON_RES.length; i++) {
            icons[i] = BitmapFactory.decodeResource(getResources(), ICON_RES[i]);
        }
    }

    public void setDetections(List<Detection> list) {
        detections.clear();
        if (list != null) detections.addAll(list);
        invalidate();
    }

    public void clear() {
        if (!detections.isEmpty()) {
            detections.clear();
            invalidate();
        }
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        if (detections.isEmpty()) return;
        float w = getWidth();
        float h = getHeight();
        if (w <= 0f || h <= 0f) return;

        float dp = density;
        float iconSize = 46f * dp;
        float pad = 7f * dp;
        float gap = 7f * dp;
        float pillH = iconSize + 2f * pad;
        float safeBottom = 72f * dp; // keep the pill clear of the bottom bar
        float margin = 6f * dp;

        for (Detection d : detections) {
            int idx = Math.max(0, Math.min(COLORS.length - 1, d.emotion));
            int color = COLORS[idx];

            RectF face = new RectF(
                    d.rect.left * w, d.rect.top * h,
                    d.rect.right * w, d.rect.bottom * h);
            face.left = Math.max(2f * dp, Math.min(w - 2f * dp, face.left));
            face.right = Math.max(2f * dp, Math.min(w - 2f * dp, face.right));
            face.top = Math.max(2f * dp, Math.min(h - 2f * dp, face.top));
            face.bottom = Math.max(2f * dp, Math.min(h - 2f * dp, face.bottom));

            float radius = 14f * dp;
            boxPaint.setColor(color);
            fillPaint.setColor((color & 0x00FFFFFF) | 0x22000000);
            canvas.drawRoundRect(face, radius, radius, fillPaint);
            canvas.drawRoundRect(face, radius, radius, boxPaint);

            String label = EmotionClassifier.LABELS_FA[idx];
            float textW = textPaint.measureText(label);
            float pillW = pad + iconSize + gap + textW + pad;
            float pillTop = face.bottom + 8f * dp;
            float maxTop = h - safeBottom - pillH - margin;
            if (pillTop > maxTop) {
                float above = face.top - 8f * dp - pillH;
                pillTop = above >= margin ? above : Math.max(margin, maxTop);
            }
            float pillLeft = (face.left + face.right) / 2f - pillW / 2f;
            pillLeft = Math.max(margin, Math.min(w - margin - pillW, pillLeft));

            RectF pill = new RectF(pillLeft, pillTop, pillLeft + pillW, pillTop + pillH);
            canvas.drawRoundRect(pill, pillH / 2f, pillH / 2f, pillPaint);

            Bitmap icon = icons[idx];
            RectF iconDst = new RectF(
                    pill.left + pad, pill.top + pad,
                    pill.left + pad + iconSize, pill.top + pad + iconSize);
            if (icon != null) {
                canvas.drawBitmap(icon, null, iconDst, iconPaint);
            } else {
                Paint fallback = fillPaint;
                fallback.setColor(color);
                canvas.drawCircle(iconDst.centerX(), iconDst.centerY(), iconSize / 2f, fallback);
                fallback.setColor((color & 0x00FFFFFF) | 0x22000000);
            }

            float textX = iconDst.right + gap + textW / 2f;
            float baseline = pill.top + pillH / 2f
                    - (textPaint.descent() + textPaint.ascent()) / 2f;
            canvas.drawText(label, textX, baseline, textPaint);
        }
    }
}
