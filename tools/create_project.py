#!/usr/bin/env python3
"""Generate the complete minimal PixelForge Android project in the repository root."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FILES = {
    "settings.gradle.kts": """pluginManagement {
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
    "build.gradle.kts": """plugins {
    id("com.android.application") version "8.7.3" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
}
""",
    "gradle.properties": """org.gradle.jvmargs=-Xmx3g -Dfile.encoding=UTF-8
org.gradle.parallel=true
org.gradle.caching=true
android.useAndroidX=true
kotlin.code.style=official
""",
    "app/build.gradle.kts": """plugins {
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
        versionCode = 1
        versionName = "0.1.0"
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
    "app/src/main/AndroidManifest.xml": """<manifest xmlns:android="http://schemas.android.com/apk/res/android">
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
    "app/src/main/java/com/pixelforge/app/MainActivity.kt": """package com.pixelforge.app

import android.app.Activity
import android.content.ContentValues
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import android.provider.OpenableColumns
import android.view.Gravity
import android.widget.Button
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.io.ByteArrayOutputStream
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

class MainActivity : Activity() {
    private lateinit var report: TextView
    private lateinit var previewImage: ImageView
    private lateinit var improvementSummary: TextView
    private var selected: Uri? = null
    private var originalSizeBytes: Long = -1L
    private var origWidth: Int = 0
    private var origHeight: Int = 0

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(28, 36, 28, 28)
        }
        layout.addView(TextView(this).apply {
            text = "PixelForge\\nAndroid Image Quality Engine"
            textSize = 25f
            gravity = Gravity.CENTER
            setPadding(0, 0, 0, 20)
        })
        layout.addView(Button(this).apply {
            text = "Choose image"
            setOnClickListener {
                startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                    type = "image/*"
                    addCategory(Intent.CATEGORY_OPENABLE)
                }, 41)
            }
        })
        layout.addView(Button(this).apply {
            text = "Analyze and export optimized copy"
            setOnClickListener { export() }
        })
        report = TextView(this).apply {
            textSize = 15f
            text = "Choose a photo to inspect dimensions, format and file size."
            setPadding(4, 20, 4, 12)
        }
        layout.addView(report)

        previewImage = ImageView(this).apply {
            adjustViewBounds = true
            maxHeight = 900
            scaleType = ImageView.ScaleType.FIT_CENTER
            setPadding(0, 8, 0, 12)
        }
        layout.addView(previewImage)

        improvementSummary = TextView(this).apply {
            textSize = 15f
            text = ""
            setPadding(4, 8, 4, 12)
        }
        layout.addView(improvementSummary)

        setContentView(ScrollView(this).apply { addView(layout) })
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 41 && resultCode == RESULT_OK) {
            selected = data?.data
            improvementSummary.text = ""
            previewImage.setImageDrawable(null)
            selected?.let { uri ->
                try {
                    val opts = BitmapFactory.Options().apply { inJustDecodeBounds = true }
                    contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, opts) }
                    origWidth = opts.outWidth
                    origHeight = opts.outHeight
                    val name = contentResolver.query(uri, null, null, null, null)?.use { c ->
                        val i = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                        if (i >= 0 && c.moveToFirst()) c.getString(i) else "Image"
                    } ?: "Image"
                    val bytes = contentResolver.openAssetFileDescriptor(uri, "r")?.use { it.length } ?: -1L
                    originalSizeBytes = bytes
                    report.text = "ANALYSIS\\nName: $name\\nFormat: ${opts.outMimeType ?: "Unknown"}\\n" +
                        "Dimensions: ${opts.outWidth} × ${opts.outHeight}\\n" +
                        "Size: ${if (bytes >= 0) "%.2f MB".format(bytes / 1048576.0) else "Unknown"}"
                } catch (e: Exception) {
                    report.text = "Analysis error: ${e.message}"
                }
            }
        }
    }

    private fun export() {
        val uri = selected ?: run {
            report.text = "Choose an image first."
            return
        }
        var bitmap: Bitmap? = null
        var outBitmap: Bitmap? = null
        try {
            bitmap = contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it) }
                ?: error("Cannot decode image")
            val maxEdge = 2048
            val longestSide = max(bitmap.width, bitmap.height).coerceAtLeast(1)
            val scale = min(1.0, maxEdge.toDouble() / longestSide)
            outBitmap = if (scale < 1.0) {
                Bitmap.createScaledBitmap(
                    bitmap,
                    (bitmap.width * scale).roundToInt().coerceAtLeast(1),
                    (bitmap.height * scale).roundToInt().coerceAtLeast(1),
                    true
                )
            } else {
                bitmap
            }

            val jpegQuality = 95
            val bytes = ByteArrayOutputStream()
            check(outBitmap.compress(Bitmap.CompressFormat.JPEG, jpegQuality, bytes))
            val imageBytes = bytes.toByteArray()

            val fileName = "PixelForge_${System.currentTimeMillis()}.jpg"
            val values = ContentValues().apply {
                put(MediaStore.Images.Media.DISPLAY_NAME, fileName)
                put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    put(MediaStore.Images.Media.RELATIVE_PATH, "${Environment.DIRECTORY_PICTURES}/PixelForge")
                    put(MediaStore.Images.Media.IS_PENDING, 1)
                }
            }

            val collection = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY)
            } else {
                MediaStore.Images.Media.EXTERNAL_CONTENT_URI
            }

            val savedUri = contentResolver.insert(collection, values)
                ?: error("Failed to create MediaStore entry")

            contentResolver.openOutputStream(savedUri)?.use { out ->
                out.write(imageBytes)
            } ?: error("Failed to open output stream")

            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                values.clear()
                values.put(MediaStore.Images.Media.IS_PENDING, 0)
                contentResolver.update(savedUri, values, null, null)
            }

            val previewDecoded = BitmapFactory.decodeByteArray(imageBytes, 0, imageBytes.size)
            previewImage.setImageBitmap(previewDecoded)

            val newSizeMb = imageBytes.size / 1048576.0
            val sizeNote = if (originalSizeBytes > 0) {
                val origMb = originalSizeBytes / 1048576.0
                val diffPercent = ((originalSizeBytes - imageBytes.size).toDouble() / originalSizeBytes) * 100.0
                if (diffPercent >= 0) {
                    "انخفض الحجم من %.2f MB إلى %.2f MB (توفير %.1f%%)".format(origMb, newSizeMb, diffPercent)
                } else {
                    "تغير الحجم من %.2f MB إلى %.2f MB (زيادة %.1f%% بسبب جودة JPEG 95)".format(origMb, newSizeMb, -diffPercent)
                }
            } else {
                "الحجم النهائي: %.2f MB".format(newSizeMb)
            }

            val dimNote = if (scale < 1.0) {
                "تم تقليص الأبعاد من ${origWidth}×${origHeight} إلى ${outBitmap.width}×${outBitmap.height} لتكون الضلع الأكبر بحد أقصى 2048px."
            } else {
                "الأبعاد (${outBitmap.width}×${outBitmap.height}) ضمن الحد الأقصى 2048px ولم تحتاج تصغيراً."
            }

            improvementSummary.text = "ملخص التحسّن بعد المعالجة:\\n" +
                "• $dimNote\\n" +
                "• $sizeNote\\n" +
                "• تم الحفظ في الاستوديو ضمن مجلد Pictures/PixelForge/$fileName"

            report.text = report.text.toString() + "\\n\\nEXPORT COMPLETE\\nSaved to Gallery: Pictures/PixelForge/$fileName\\n" +
                "Output: ${outBitmap.width} × ${outBitmap.height}\\nJPEG quality: $jpegQuality\\n" +
                "Size: %.2f MB".format(newSizeMb)
        } catch (e: Exception) {
            report.text = "Export failed: ${e.message}"
        } finally {
            if (outBitmap != null && outBitmap !== bitmap && !outBitmap.isRecycled) {
                outBitmap.recycle()
            }
            if (bitmap != null && !bitmap.isRecycled) {
                bitmap.recycle()
            }
        }
    }
}
"""
}


def main() -> None:
    for name, content in FILES.items():
        p = ROOT / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"Generated {len(FILES)} project files.")


if __name__ == "__main__":
    main()
