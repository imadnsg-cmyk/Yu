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
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.os.Bundle
import android.provider.OpenableColumns
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

class MainActivity : Activity() {
    private lateinit var report: TextView
    private var selected: Uri? = null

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
            setPadding(0, 0, 0, 24)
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
            setPadding(4, 24, 4, 4)
        }
        layout.addView(report)
        setContentView(ScrollView(this).apply { addView(layout) })
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 41 && resultCode == RESULT_OK) {
            selected = data?.data
            selected?.let { uri ->
                try {
                    val opts = BitmapFactory.Options().apply { inJustDecodeBounds = true }
                    contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, opts) }
                    val name = contentResolver.query(uri, null, null, null, null)?.use { c ->
                        val i = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                        if (i >= 0 && c.moveToFirst()) c.getString(i) else "Image"
                    } ?: "Image"
                    val bytes = contentResolver.openAssetFileDescriptor(uri, "r")?.use { it.length } ?: -1L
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
            val bytes = ByteArrayOutputStream()
            check(outBitmap.compress(Bitmap.CompressFormat.JPEG, 95, bytes))
            val outDir = getExternalFilesDir(null) ?: filesDir
            val file = File(outDir, "PixelForge_${System.currentTimeMillis()}.jpg")
            FileOutputStream(file).use { it.write(bytes.toByteArray()) }
            report.text = report.text.toString() + "\\n\\nEXPORT COMPLETE\\n${file.absolutePath}\\n" +
                "Output: ${outBitmap.width} × ${outBitmap.height}\\nJPEG quality: 95\\n" +
                "Size: %.2f MB".format(bytes.size() / 1048576.0)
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
