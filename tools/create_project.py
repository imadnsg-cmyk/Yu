
#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FILES = {
    "settings.gradle.kts": """
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "PixelForge"
include(":app")
""",
    "build.gradle.kts": """
plugins {
    id("com.android.application") version "8.7.3" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
}
""",
    "gradle.properties": """
org.gradle.jvmargs=-Xmx3g -Dfile.encoding=UTF-8
org.gradle.parallel=true
org.gradle.caching=true
android.useAndroidX=true
kotlin.code.style=official
""",
    "app/build.gradle.kts": """
plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.pixelforge.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.pixelforge.app"
        minSdk = 26
        targetSdk = 35
        versionCode = 2
        versionName = "0.2.0"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }
}
""",
    "app/src/main/AndroidManifest.xml": """
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application
        android:theme="@android:style/Theme.Material.Light.NoActionBar"
        android:label="PixelForge"
        android:allowBackup="false"
        android:supportsRtl="true">
        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""",
    "app/src/main/java/com/pixelforge/app/MainActivity.kt": r"""
package com.pixelforge.app

import android.app.Activity
import android.content.ContentValues
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Typeface
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import android.provider.OpenableColumns
import android.view.Gravity
import android.view.ViewGroup
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Spinner
import android.widget.TextView
import android.widget.Toast
import java.io.ByteArrayOutputStream
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

class MainActivity : Activity() {

    private lateinit var report: TextView
    private lateinit var preview: ImageView
    private lateinit var captionInput: EditText
    private lateinit var overlayInput: EditText
    private lateinit var sizeSpinner: Spinner
    private lateinit var qualitySpinner: Spinner
    private lateinit var shareButton: Button

    private var selectedUri: Uri? = null
    private var savedUri: Uri? = null
    private var originalWidth = 0
    private var originalHeight = 0
    private var originalBytes = -1L

    private fun dp(value: Int): Int =
        (value * resources.displayMetrics.density).roundToInt()

    private fun makeButton(label: String, action: () -> Unit): Button {
        return Button(this).apply {
            text = label
            textSize = 14f
            setOnClickListener { action() }
        }
    }

    private fun addText(
        parent: LinearLayout,
        value: String,
        size: Float = 16f,
        bold: Boolean = false
    ) {
        parent.addView(TextView(this).apply {
            text = value
            textSize = size
            if (bold) setTypeface(null, Typeface.BOLD)
            setPadding(4, dp(8), 4, dp(8))
        })
    }

    private fun addSpace(parent: LinearLayout, height: Int = 8) {
        parent.addView(TextView(this), LinearLayout.LayoutParams(
            1, dp(height)
        ))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(18), dp(18), dp(24))
        }

        val scroll = ScrollView(this)
        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
        }

        addText(content, "PixelForge", 29f, true)
        addText(content, "Image Quality & iOS Style Studio", 14f)

        addSpace(content, 12)

        content.addView(makeButton("Choose Image") {
            val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                type = "image/*"
                addCategory(Intent.CATEGORY_OPENABLE)
            }
            startActivityForResult(intent, 41)
        })

        report = TextView(this).apply {
            text = "Choose an image to begin."
            textSize = 14f
            setPadding(4, dp(12), 4, dp(12))
        }
        content.addView(report)

        preview = ImageView(this).apply {
            adjustViewBounds = true
            maxHeight = dp(420)
            scaleType = ImageView.ScaleType.FIT_CENTER
        }
        content.addView(preview)

        addSpace(content, 16)
        addText(content, "EXPORT SETTINGS", 18f, true)

        addText(content, "Maximum image dimension")
        sizeSpinner = Spinner(this).apply {
            adapter = ArrayAdapter(
                this@MainActivity,
                android.R.layout.simple_spinner_dropdown_item,
                listOf("1080 px", "2048 px", "Original size")
            )
            setSelection(1)
        }
        content.addView(sizeSpinner)

        addText(content, "JPEG quality")
        qualitySpinner = Spinner(this).apply {
            adapter = ArrayAdapter(
                this@MainActivity,
                android.R.layout.simple_spinner_dropdown_item,
                listOf("85", "90", "95", "100")
            )
            setSelection(2)
        }
        content.addView(qualitySpinner)

        addSpace(content, 16)
        addText(content, "CAPTION STUDIO", 18f, true)
        addText(content, "Write a caption, then copy it into Instagram or Snapchat.")

        captionInput = EditText(this).apply {
            hint = "Write your caption here..."
            minLines = 3
            gravity = Gravity.TOP
            textSize = 16f
        }
        content.addView(captionInput)

        content.addView(makeButton("Copy Caption") {
            val text = captionInput.text.toString()
            if (text.isBlank()) {
                Toast.makeText(this, "Write a caption first", Toast.LENGTH_SHORT).show()
            } else {
                val clipboard = getSystemService(CLIPBOARD_SERVICE) as android.content.ClipboardManager
                clipboard.setPrimaryClip(
                    android.content.ClipData.newPlainText("PixelForge Caption", text)
                )
                Toast.makeText(this, "Caption copied", Toast.LENGTH_SHORT).show()
            }
        })

        addSpace(content, 16)
        addText(content, "PHOTO TEXT STUDIO", 18f, true)
        addText(content, "Text and emoji will be rendered onto the exported image.")

        overlayInput = EditText(this).apply {
            hint = "Example: Hello ❤️ ✨ 📸"
            minLines = 2
            gravity = Gravity.TOP
            textSize = 17f
        }
        content.addView(overlayInput)

        addText(content, "The overlay is centered near the bottom of the image.")

        addSpace(content, 12)

        content.addView(makeButton("Analyze and Export Image") {
            exportImage()
        })

        shareButton = makeButton("Share Exported Image") {
            shareImage()
        }
        shareButton.isEnabled = false
        content.addView(shareButton)

        addSpace(content, 12)

        val footer = TextView(this).apply {
            text = "PixelForge 0.2.0"
            gravity = Gravity.CENTER
            textSize = 12f
            setPadding(0, dp(20), 0, dp(10))
        }
        content.addView(footer)

        scroll.addView(content)
        root.addView(scroll, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.MATCH_PARENT
        ))
        setContentView(root)
    }

    override fun onActivityResult(
        requestCode: Int,
        resultCode: Int,
        data: Intent?
    ) {
        super.onActivityResult(requestCode, resultCode, data)

        if (requestCode != 41 || resultCode != RESULT_OK) return

        selectedUri = data?.data
        savedUri = null
        shareButton.isEnabled = false
        preview.setImageDrawable(null)

        val uri = selectedUri ?: return

        try {
            val options = BitmapFactory.Options().apply {
                inJustDecodeBounds = true
            }

            contentResolver.openInputStream(uri)?.use {
                BitmapFactory.decodeStream(it, null, options)
            }

            originalWidth = options.outWidth
            originalHeight = options.outHeight

            originalBytes = contentResolver
                .openAssetFileDescriptor(uri, "r")
                ?.use { it.length } ?: -1L

            val name = contentResolver.query(
                uri, null, null, null, null
            )?.use { cursor ->
                val index = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                if (index >= 0 && cursor.moveToFirst()) {
                    cursor.getString(index)
                } else {
                    "Image"
                }
            } ?: "Image"

            report.text =
                "IMAGE ANALYSIS\n" +
                "Name: $name\n" +
                "Format: ${options.outMimeType ?: "Unknown"}\n" +
                "Dimensions: $originalWidth × $originalHeight\n" +
                "Size: ${formatSize(originalBytes)}"

        } catch (e: Exception) {
            report.text = "Analysis error: ${e.message}"
        }
    }

    private fun formatSize(bytes: Long): String {
        if (bytes < 0) return "Unknown"
        return "%.2f MB".format(bytes / 1048576.0)
    }

    private fun exportImage() {
        val uri = selectedUri
        if (uri == null) {
            Toast.makeText(this, "Choose an image first", Toast.LENGTH_SHORT).show()
            return
        }

        var source: Bitmap? = null
        var output: Bitmap? = null

        try {
            source = contentResolver.openInputStream(uri)?.use {
                BitmapFactory.decodeStream(it)
            } ?: error("Cannot decode image")

            val maxEdge = when (sizeSpinner.selectedItemPosition) {
                0 -> 1080
                1 -> 2048
                else -> 0
            }

            val longest = max(source.width, source.height).coerceAtLeast(1)
            val scale = if (maxEdge > 0) {
                min(1.0, maxEdge.toDouble() / longest)
            } else {
                1.0
            }

            val width = (source.width * scale).roundToInt().coerceAtLeast(1)
            val height = (source.height * scale).roundToInt().coerceAtLeast(1)

            val scaled = if (width != source.width || height != source.height) {
                Bitmap.createScaledBitmap(source, width, height, true)
            } else {
                source
            }

            output = scaled.copy(Bitmap.Config.ARGB_8888, true)
                ?: error("Cannot prepare output bitmap")

            if (scaled !== source) scaled.recycle()

            val overlay = overlayInput.text.toString().trim()

            if (overlay.isNotEmpty()) {
                drawOverlay(output, overlay)
            }

            val quality = when (qualitySpinner.selectedItemPosition) {
                0 -> 85
                1 -> 90
                2 -> 95
                else -> 100
            }

            val stream = ByteArrayOutputStream()
            check(output.compress(Bitmap.CompressFormat.JPEG, quality, stream))
            val imageBytes = stream.toByteArray()

            val filename = "PixelForge_${System.currentTimeMillis()}.jpg"

            val values = ContentValues().apply {
                put(MediaStore.Images.Media.DISPLAY_NAME, filename)
                put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
                put(
                    MediaStore.Images.Media.RELATIVE_PATH,
                    "${Environment.DIRECTORY_PICTURES}/PixelForge"
                )
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    put(MediaStore.Images.Media.IS_PENDING, 1)
                }
            }

            val collection = MediaStore.Images.Media.getContentUri(
                MediaStore.VOLUME_EXTERNAL_PRIMARY
            )

            val destination = contentResolver.insert(collection, values)
                ?: error("Cannot create output file")

            try {
                contentResolver.openOutputStream(destination)?.use {
                    it.write(imageBytes)
                } ?: error("Cannot write output file")

                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    val finished = ContentValues().apply {
                        put(MediaStore.Images.Media.IS_PENDING, 0)
                    }
                    contentResolver.update(destination, finished, null, null)
                }
            } catch (e: Exception) {
                contentResolver.delete(destination, null, null)
                throw e
            }

            savedUri = destination
            shareButton.isEnabled = true

            preview.setImageBitmap(output)

            val outputSize = imageBytes.size
            val difference = if (originalBytes > 0) {
                ((originalBytes - outputSize).toDouble() / originalBytes) * 100.0
            } else {
                0.0
            }

            report.text =
                "EXPORT COMPLETE\n\n" +
                "Original: $originalWidth × $originalHeight\n" +
                "Output: ${output.width} × ${output.height}\n" +
                "JPEG quality: $quality\n" +
                "Output size: ${formatSize(outputSize.toLong())}\n" +
                "Size change: ${"%.1f".format(difference)}%\n\n" +
                "Saved in Pictures/PixelForge\n" +
                "Overlay: ${if (overlay.isEmpty()) "None" else "Applied"}"

            Toast.makeText(this, "Image exported successfully", Toast.LENGTH_SHORT).show()

        } catch (e: Exception) {
            report.text = "EXPORT FAILED\n${e.message}"
            Toast.makeText(this, "Export failed: ${e.message}", Toast.LENGTH_LONG).show()
        } finally {
            output?.let {
                if (!it.isRecycled) it.recycle()
            }
            source?.let {
                if (!it.isRecycled) it.recycle()
            }
        }
    }

    private fun drawOverlay(bitmap: Bitmap, text: String) {
        val canvas = Canvas(bitmap)

        val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.WHITE
            textSize = (bitmap.width * 0.055f).coerceIn(28f, 90f)
            textAlign = Paint.Align.CENTER
            typeface = Typeface.create("sans-serif", Typeface.BOLD)
            setShadowLayer(5f, 2f, 2f, Color.BLACK)
        }

        val lines = text.split("\n")
        val lineHeight = paint.textSize * 1.3f
        val bottomMargin = bitmap.height * 0.09f
        var y = bitmap.height - bottomMargin -
            (lines.size - 1) * lineHeight

        for (line in lines) {
            canvas.drawText(line, bitmap.width / 2f, y, paint)
            y += lineHeight
        }
    }

    private fun shareImage() {
        val uri = savedUri
        if (uri == null) {
            Toast.makeText(this, "Export an image first", Toast.LENGTH_SHORT).show()
            return
        }

        val intent = Intent(Intent.ACTION_SEND).apply {
            type = "image/jpeg"
            putExtra(Intent.EXTRA_STREAM, uri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }

        startActivity(Intent.createChooser(intent, "Share PixelForge image"))
    }
}
"""
}


def main():
    for name, content in FILES.items():
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content.strip() + "\n", encoding="utf-8")

    print(f"Generated {len(FILES)} PixelForge project files.")


if __name__ == "__main__":
    main()
