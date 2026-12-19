package ir.mehtiuo.emotioncamera;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.PointF;
import android.graphics.RectF;
import android.hardware.Camera;
import android.media.FaceDetector;
import android.net.Uri;
import android.os.Bundle;
import android.os.SystemClock;
import android.provider.Settings;
import android.util.DisplayMetrics;
import android.util.Log;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Single-screen offline facial emotion detector.
 *
 * Preview frames come from the camera, are rotated/mirrored to match the
 * on-screen preview, scanned with Android's built-in FaceDetector, and each
 * face crop is classified by a bundled TFLite model. Results are drawn by
 * OverlayView below each face.
 */
@SuppressWarnings("deprecation")
public class MainActivity extends Activity implements SurfaceHolder.Callback {
    private static final String TAG = "EmotionCamera";
    private static final int REQ_CAMERA = 100;
    private static final int MAX_FACES = 5;
    private static final long FRAME_INTERVAL_MS = 280L;
    private static final float MIN_FACE_CONFIDENCE = 0.35f;

    private SurfaceView previewView;
    private OverlayView overlayView;
    private TextView hintView;
    private Button switchButton;
    private LinearLayout permissionPanel;
    private TextView permissionMessage;
    private Button grantButton;

    private SurfaceHolder surfaceHolder;
    private boolean surfaceReady;
    private boolean resumed;
    private boolean hasCameraPermission;
    private boolean permissionRequested;
    private boolean frontPreferred = true;
    private boolean frontAvailable;
    private boolean backAvailable;

    private Camera camera;
    private boolean isFront;
    private int camWidth;
    private int camHeight;
    private int analysisRotation = 90;
    private boolean analysisMirror = false;

    private EmotionClassifier classifier;
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final AtomicBoolean analyzing = new AtomicBoolean(false);
    private long lastSubmitMs;
    private volatile int generation;
    private volatile boolean destroyed;

    // Only touched on the worker thread (except being replaced when a new generation starts).
    private List<Track> tracks = new ArrayList<>();
    private int tracksGeneration = -1;

    private static class Track {
        float cx, cy;
        float[] probs;
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        setContentView(R.layout.activity_main);

        previewView = findViewById(R.id.preview);
        overlayView = findViewById(R.id.overlay);
        hintView = findViewById(R.id.hint);
        switchButton = findViewById(R.id.switchCamera);
        permissionPanel = findViewById(R.id.permissionPanel);
        permissionMessage = findViewById(R.id.permissionMessage);
        grantButton = findViewById(R.id.grantButton);

        surfaceHolder = previewView.getHolder();
        surfaceHolder.addCallback(this);

        try {
            classifier = new EmotionClassifier(getAssets());
        } catch (Throwable t) {
            Log.e(TAG, "Cannot load emotion model", t);
            classifier = null;
            hintView.setText(R.string.camera_error);
        }

        detectAvailableCameras();
        switchButton.setVisibility(frontAvailable && backAvailable ? View.VISIBLE : View.GONE);
        switchButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                switchCamera();
            }
        });
        grantButton.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                onGrantClicked();
            }
        });

        hasCameraPermission = checkSelfPermission(Manifest.permission.CAMERA)
                == PackageManager.PERMISSION_GRANTED;
        if (!hasCameraPermission) {
            permissionPanel.setVisibility(View.VISIBLE);
            permissionRequested = true;
            requestPermissions(new String[]{Manifest.permission.CAMERA}, REQ_CAMERA);
        }
    }

    private void detectAvailableCameras() {
        frontAvailable = false;
        backAvailable = false;
        try {
            int n = Camera.getNumberOfCameras();
            Camera.CameraInfo info = new Camera.CameraInfo();
            for (int i = 0; i < n; i++) {
                Camera.getCameraInfo(i, info);
                if (info.facing == Camera.CameraInfo.CAMERA_FACING_FRONT) frontAvailable = true;
                else if (info.facing == Camera.CameraInfo.CAMERA_FACING_BACK) backAvailable = true;
            }
        } catch (Throwable t) {
            Log.w(TAG, "Cannot enumerate cameras", t);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        resumed = true;
        boolean granted = checkSelfPermission(Manifest.permission.CAMERA)
                == PackageManager.PERMISSION_GRANTED;
        if (granted) {
            hasCameraPermission = true;
            permissionPanel.setVisibility(View.GONE);
        }
        maybeStartCamera();
    }

    @Override
    protected void onPause() {
        super.onPause();
        resumed = false;
        stopCamera();
    }

    @Override
    protected void onDestroy() {
        destroyed = true;
        super.onDestroy();
        stopCamera();
        executor.shutdownNow();
        if (classifier != null) classifier.close();
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode != REQ_CAMERA) return;
        boolean granted = grantResults.length > 0
                && grantResults[0] == PackageManager.PERMISSION_GRANTED;
        hasCameraPermission = granted;
        if (granted) {
            permissionPanel.setVisibility(View.GONE);
            maybeStartCamera();
        } else {
            showPermissionDeniedPanel();
        }
    }

    private void showPermissionDeniedPanel() {
        permissionPanel.setVisibility(View.VISIBLE);
        permissionMessage.setVisibility(View.VISIBLE);
        boolean canAskAgain = shouldShowRequestPermissionRationale(Manifest.permission.CAMERA);
        grantButton.setText(canAskAgain ? R.string.grant_permission : R.string.permission_open_settings);
    }

    private void onGrantClicked() {
        if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
            hasCameraPermission = true;
            permissionPanel.setVisibility(View.GONE);
            maybeStartCamera();
            return;
        }
        if (shouldShowRequestPermissionRationale(Manifest.permission.CAMERA)) {
            requestPermissions(new String[]{Manifest.permission.CAMERA}, REQ_CAMERA);
        } else if (permissionRequested) {
            // Permanently denied: take the user to this app's settings page.
            try {
                Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.parse("package:" + getPackageName()));
                startActivity(intent);
            } catch (Throwable t) {
                Toast.makeText(this, R.string.permission_denied, Toast.LENGTH_LONG).show();
            }
        } else {
            permissionRequested = true;
            requestPermissions(new String[]{Manifest.permission.CAMERA}, REQ_CAMERA);
        }
    }

    private void switchCamera() {
        if (!(frontAvailable && backAvailable)) return;
        frontPreferred = !frontPreferred;
        stopCamera();
        maybeStartCamera();
    }

    private void maybeStartCamera() {
        if (!resumed || !surfaceReady || !hasCameraPermission || camera != null || destroyed) return;
        if (classifier == null) return;
        startCamera();
    }

    private void startCamera() {
        int number = 0;
        try {
            number = Camera.getNumberOfCameras();
        } catch (Throwable ignored) {
        }
        if (number <= 0) {
            hintView.setText(R.string.no_camera);
            hintView.setVisibility(View.VISIBLE);
            return;
        }
        int frontId = -1, backId = -1;
        Camera.CameraInfo info = new Camera.CameraInfo();
        try {
            for (int i = 0; i < number; i++) {
                Camera.getCameraInfo(i, info);
                if (info.facing == Camera.CameraInfo.CAMERA_FACING_FRONT && frontId < 0) frontId = i;
                else if (info.facing == Camera.CameraInfo.CAMERA_FACING_BACK && backId < 0) backId = i;
            }
        } catch (Throwable t) {
            Log.e(TAG, "getCameraInfo failed", t);
        }
        int id = frontPreferred && frontId >= 0 ? frontId : (backId >= 0 ? backId : frontId);
        if (id < 0) {
            hintView.setText(R.string.no_camera);
            hintView.setVisibility(View.VISIBLE);
            return;
        }
        Camera c = null;
        try {
            Camera.getCameraInfo(id, info);
            boolean front = info.facing == Camera.CameraInfo.CAMERA_FACING_FRONT;
            c = Camera.open(id);
            Camera.Parameters params = c.getParameters();
            Camera.Size size = choosePreviewSize(params.getSupportedPreviewSizes());
            if (size != null) {
                params.setPreviewSize(size.width, size.height);
                List<String> focusModes = params.getSupportedFocusModes();
                if (focusModes != null
                        && focusModes.contains(Camera.Parameters.FOCUS_MODE_CONTINUOUS_VIDEO)) {
                    params.setFocusMode(Camera.Parameters.FOCUS_MODE_CONTINUOUS_VIDEO);
                }
            }
            try {
                c.setParameters(params);
            } catch (RuntimeException e) {
                Camera.Parameters fallback = c.getParameters();
                if (size != null) fallback.setPreviewSize(size.width, size.height);
                c.setParameters(fallback);
            }
            Camera.Size actual = c.getParameters().getPreviewSize();
            isFront = front;
            camWidth = actual.width;
            camHeight = actual.height;
            analysisRotation = calcDisplayOrientation(info, front);
            analysisMirror = front;
            c.setDisplayOrientation(analysisRotation);
            c.setPreviewDisplay(surfaceHolder);
            int bufferSize = camWidth * camHeight * 3 / 2;
            for (int i = 0; i < 3; i++) c.addCallbackBuffer(new byte[bufferSize]);
            camera = c;
            generation++;
            c.setPreviewCallbackWithBuffer(previewCallback);
            c.startPreview();
            overlayView.clear();
            hintView.setText(R.string.hint_face);
            hintView.setVisibility(View.VISIBLE);
        } catch (Throwable t) {
            Log.e(TAG, "startCamera failed", t);
            if (c != null) {
                try { c.setPreviewCallbackWithBuffer(null); } catch (Throwable ignored) {}
                try { c.release(); } catch (Throwable ignored) {}
            }
            camera = null;
            hintView.setText(R.string.camera_error);
            hintView.setVisibility(View.VISIBLE);
            Toast.makeText(this, R.string.camera_error, Toast.LENGTH_SHORT).show();
        }
    }

    private void stopCamera() {
        generation++;
        analyzing.set(false);
        Camera c = camera;
        camera = null;
        if (c != null) {
            try { c.setPreviewCallbackWithBuffer(null); } catch (Throwable ignored) {}
            try { c.stopPreview(); } catch (Throwable ignored) {}
            try { c.release(); } catch (Throwable ignored) {}
        }
        if (overlayView != null) overlayView.clear();
    }

    private static int calcDisplayOrientation(Camera.CameraInfo info, boolean front) {
        int degrees = 0; // the activity is locked to portrait
        int result;
        if (front) {
            result = (info.orientation + degrees) % 360;
            result = (360 - result) % 360; // compensate the mirror
        } else {
            result = (info.orientation - degrees + 360) % 360;
        }
        return result;
    }

    private Camera.Size choosePreviewSize(List<Camera.Size> sizes) {
        if (sizes == null || sizes.isEmpty()) return null;
        DisplayMetrics dm = getResources().getDisplayMetrics();
        float screenAspect = (float) Math.max(dm.widthPixels, dm.heightPixels)
                / Math.max(1, Math.min(dm.widthPixels, dm.heightPixels));
        Camera.Size best = null;
        float bestScore = Float.MAX_VALUE;
        for (Camera.Size s : sizes) {
            if (s == null || s.width <= 0 || s.height <= 0) continue;
            if ((s.width & 1) != 0 || (s.height & 1) != 0) continue;
            long area = (long) s.width * s.height;
            if (area < 320L * 240L || area > 1280L * 720L) continue;
            float aspect = (float) Math.max(s.width, s.height) / Math.min(s.width, s.height);
            float score = Math.abs(aspect - screenAspect)
                    + Math.abs(area - 640f * 480f) / (1280f * 720f) * 0.25f;
            if (score < bestScore) {
                bestScore = score;
                best = s;
            }
        }
        if (best == null) {
            for (Camera.Size s : sizes) {
                if (s != null && (s.width & 1) == 0 && (s.height & 1) == 0
                        && (long) s.width * s.height <= 1920L * 1080L) {
                    best = s;
                    break;
                }
            }
        }
        if (best == null) best = sizes.get(0);
        return best;
    }

    private final Camera.PreviewCallback previewCallback = new Camera.PreviewCallback() {
        @Override
        public void onPreviewFrame(byte[] data, Camera cam) {
            if (data == null) return;
            final int w = camWidth;
            final int h = camHeight;
            final int rot = analysisRotation;
            final boolean mirror = analysisMirror;
            final int gen = generation;
            boolean submit = false;
            byte[] yCopy = null;
            long now = SystemClock.elapsedRealtime();
            if (!destroyed && classifier != null && w > 0 && h > 0 && data.length >= w * h
                    && !analyzing.get() && now - lastSubmitMs >= FRAME_INTERVAL_MS) {
                yCopy = new byte[w * h];
                System.arraycopy(data, 0, yCopy, 0, yCopy.length);
                analyzing.set(true);
                lastSubmitMs = now;
                submit = true;
            }
            if (cam == camera) {
                try { cam.addCallbackBuffer(data); } catch (Throwable ignored) {}
            }
            if (submit) {
                final byte[] frameY = yCopy;
                try {
                    executor.execute(new Runnable() {
                        @Override
                        public void run() {
                            try {
                                analyzeFrame(frameY, w, h, rot, mirror, gen);
                            } catch (Throwable t) {
                                Log.e(TAG, "analyzeFrame failed", t);
                            } finally {
                                analyzing.set(false);
                            }
                        }
                    });
                } catch (Throwable t) {
                    analyzing.set(false);
                }
            }
        }
    };

    private void analyzeFrame(byte[] yPlane, int camW, int camH,
                              int rotation, boolean mirror, int gen) {
        if (destroyed || gen != generation || classifier == null) return;
        if (gen != tracksGeneration) {
            tracks = new ArrayList<>();
            tracksGeneration = gen;
        }
        int outW, outH;
        if (rotation == 90 || rotation == 270) {
            outW = camH;
            outH = camW;
        } else {
            outW = camW;
            outH = camH;
        }
        if ((outW & 1) != 0 || (outH & 1) != 0) return;

        // Build an upright (and, for the selfie camera, mirrored) grayscale bitmap
        // from the NV21 luminance plane.
        int[] pixels = new int[outW * outH];
        for (int sy = 0; sy < camH; sy++) {
            int rowBase = sy * camW;
            for (int sx = 0; sx < camW; sx++) {
                int g = yPlane[rowBase + sx] & 0xFF;
                int x = mirror ? (camW - 1 - sx) : sx;
                int dx, dy;
                switch (rotation) {
                    case 90:
                        dx = outW - 1 - sy;
                        dy = x;
                        break;
                    case 180:
                        dx = outW - 1 - x;
                        dy = outH - 1 - sy;
                        break;
                    case 270:
                        dx = sy;
                        dy = outH - 1 - x;
                        break;
                    default:
                        dx = x;
                        dy = sy;
                        break;
                }
                pixels[dy * outW + dx] = 0xFF000000 | (g << 16) | (g << 8) | g;
            }
        }

        Bitmap bitmap = Bitmap.createBitmap(outW, outH, Bitmap.Config.RGB_565);
        bitmap.setPixels(pixels, 0, outW, 0, 0, outW, outH);
        List<Detection> detections = new ArrayList<>();
        List<Track> newTracks = new ArrayList<>();
        try {
            FaceDetector detector = new FaceDetector(outW, outH, MAX_FACES);
            FaceDetector.Face[] faces = new FaceDetector.Face[MAX_FACES];
            int count = detector.findFaces(bitmap, faces);
            for (int i = 0; i < count; i++) {
                FaceDetector.Face face = faces[i];
                if (face == null) continue;
                if (face.confidence() < MIN_FACE_CONFIDENCE) continue;
                PointF mid = new PointF();
                face.getMidPoint(mid);
                float d = face.eyesDistance();
                if (d < 6f) continue;

                // Face box relative to the eye midpoint and eye distance.
                float left = mid.x - 1.15f * d;
                float right = mid.x + 1.15f * d;
                float top = mid.y - 1.05f * d;
                float bottom = mid.y + 1.75f * d;

                int x0 = Math.max(0, Math.round(left));
                int y0 = Math.max(0, Math.round(top));
                int x1 = Math.min(outW, Math.round(right));
                int y1 = Math.min(outH, Math.round(bottom));
                if (x1 - x0 < 12 || y1 - y0 < 12) continue;

                Bitmap crop = Bitmap.createBitmap(bitmap, x0, y0, x1 - x0, y1 - y0);
                Bitmap scaled = Bitmap.createScaledBitmap(
                        crop, EmotionClassifier.INPUT_SIZE, EmotionClassifier.INPUT_SIZE, true);
                float[] probs = classifier.classify(scaled);
                scaled.recycle();
                crop.recycle();
                if (probs == null) continue;

                // Light temporal smoothing so the shown emotion does not flicker.
                float cx = (left + right) * 0.5f / outW;
                float cy = (top + bottom) * 0.5f / outH;
                Track match = null;
                float bestDist = 0.20f;
                for (Track t : tracks) {
                    float ddx = t.cx - cx;
                    float ddy = t.cy - cy;
                    float dist = (float) Math.sqrt(ddx * ddx + ddy * ddy);
                    if (dist < bestDist) {
                        bestDist = dist;
                        match = t;
                    }
                }
                float[] smoothed;
                if (match != null) {
                    smoothed = new float[probs.length];
                    float sum = 0f;
                    for (int k = 0; k < probs.length; k++) {
                        smoothed[k] = 0.55f * match.probs[k] + 0.45f * probs[k];
                        sum += smoothed[k];
                    }
                    if (sum > 0f) {
                        for (int k = 0; k < smoothed.length; k++) smoothed[k] /= sum;
                    }
                } else {
                    smoothed = probs;
                }
                int emotion = 0;
                float best = smoothed[0];
                for (int k = 1; k < smoothed.length; k++) {
                    if (smoothed[k] > best) {
                        best = smoothed[k];
                        emotion = k;
                    }
                }
                Track nt = new Track();
                nt.cx = cx;
                nt.cy = cy;
                nt.probs = smoothed;
                newTracks.add(nt);

                RectF rect = new RectF(
                        clamp01(left / outW), clamp01(top / outH),
                        clamp01(right / outW), clamp01(bottom / outH));
                detections.add(new Detection(rect, emotion, best));
            }
        } catch (Throwable t) {
            Log.e(TAG, "Face detection failed", t);
        } finally {
            bitmap.recycle();
        }
        tracks = newTracks;

        final List<Detection> result = detections;
        runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (destroyed || gen != generation) return;
                overlayView.setDetections(result);
                hintView.setVisibility(result.isEmpty() ? View.VISIBLE : View.GONE);
            }
        });
    }

    private static float clamp01(float v) {
        return v < 0f ? 0f : (v > 1f ? 1f : v);
    }

    @Override
    public void surfaceCreated(SurfaceHolder holder) {
        surfaceReady = true;
        maybeStartCamera();
    }

    @Override
    public void surfaceChanged(SurfaceHolder holder, int format, int width, int height) {
        overlayView.invalidate();
    }

    @Override
    public void surfaceDestroyed(SurfaceHolder holder) {
        surfaceReady = false;
        stopCamera();
    }
}
