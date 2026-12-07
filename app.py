import csv
import io
from pathlib import Path
from typing import Any

import streamlit as st

from fuzzy_sugeno import TERMS, infer_sugeno
from flood_dataset import (
    load_flood_dataset,
    score_flood_dataset,
    serialize_scored_dataset,
)
from sample_submission import find_sample_submission, load_sample_submission


st.set_page_config(
    page_title="Zonasi Risiko Banjir | Fuzzy Sugeno",
    page_icon="🌧️",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background: #f4f7fb; }
    .block-container { max-width: 1180px; padding-top: 2rem; }
    .hero {
        padding: 2rem 2.2rem; border-radius: 22px; color: white;
        background: linear-gradient(120deg, #102d46 0%, #126e82 58%, #32a6a0 100%);
        margin-bottom: 1.2rem;
    }
    .hero h1 { color: white; font-size: 2.3rem; margin-bottom: .4rem; }
    .hero p { color: #e4f4f5; font-size: 1.05rem; margin: 0; }
    .notice {
        background: #fff7e6; border-left: 5px solid #e6a23c;
        border-radius: 8px; padding: 1rem 1.1rem; color: #493710;
    }
    .result-card {
        padding: 1.4rem; text-align: center; border-radius: 16px;
        background: white; border: 1px solid #e4eaf1;
    }
    .result-card strong { display: block; font-size: 2rem; color: #123b55; }
    .muted { color: #617386; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <section class="hero">
      <h1>Zonasi Risiko Banjir</h1>
      <p>Implementasi Metode Fuzzy Sugeno berdasarkan curah hujan dan ketinggian air</p>
    </section>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Pengaturan skala")
    rainfall_max = st.number_input(
        "Batas maksimum curah hujan (mm/hari)",
        min_value=1.0,
        max_value=10000.0,
        value=300.0,
        step=10.0,
    )
    water_level_max = st.number_input(
        "Batas maksimum ketinggian air (cm)",
        min_value=1.0,
        max_value=10000.0,
        value=300.0,
        step=10.0,
    )
    st.caption(
        "Batas ini mengatur rentang fungsi keanggotaan. Sesuaikan dengan "
        "satuan dan kondisi lokasi penelitian."
    )
    mode = st.radio(
        "Mode aplikasi",
        [
            "Analisis satu lokasi",
            "Analisis dataset bawaan",
            "Analisis CSV",
            "Lihat sample submission",
        ],
    )

st.markdown(
    """
    <div class="notice">
    <b>Catatan metode:</b> dataset bawaan berisi pengukuran curah hujan dan
    ketinggian air, tetapi skor tetap dihitung menggunakan aturan Sugeno
    prototipe yang transparan. Aturan dan ambang zona belum dikalibrasi atau
    divalidasi terhadap data kejadian banjir setempat.
    </div>
    """,
    unsafe_allow_html=True,
)


def display_result(result: dict[str, Any]) -> None:
    zone = result["zona"]
    color = {"Rendah": "#25855a", "Sedang": "#c17a12", "Tinggi": "#c34242"}[
        zone
    ]
    left, right = st.columns([1, 1])
    with left:
        st.markdown(
            f"""
            <div class="result-card">
              <span class="muted">Skor risiko Sugeno</span>
              <strong>{result["skor"]:.1f} / 100</strong>
              <span style="font-size:1.2rem;color:{color};font-weight:700">
                Zona {zone}
              </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(min(max(result["skor"] / 100, 0.0), 1.0))
        st.caption(
            "Klasifikasi: Rendah < 35; Sedang 35–<65; Tinggi ≥ 65. "
            "Ini indikator prototipe, bukan peringatan resmi."
        )
    with right:
        st.subheader("Derajat keanggotaan")
        for label, key in (
            ("Curah hujan", "keanggotaan_curah_hujan"),
            ("Ketinggian air", "keanggotaan_ketinggian_air"),
        ):
            st.markdown(f"**{label}**")
            for term in TERMS:
                degree = result[key][term]
                st.caption(f"{term}: {degree:.2f}")
                st.progress(degree)

    with st.expander("Lihat perhitungan aturan Sugeno"):
        active = [
            {
                "Aturan": (
                    f"Jika hujan {rule['curah_hujan'].lower()} dan air "
                    f"{rule['ketinggian_air'].lower()}"
                ),
                "Kekuatan aturan": round(rule["kekuatan"], 4),
                "Nilai konsekuen (z)": rule["konsekuen"],
            }
            for rule in result["aturan"]
            if rule["kekuatan"] > 0
        ]
        st.dataframe(
            active,
            hide_index=True,
            alt="Aturan Sugeno aktif dan nilai konsekuennya",
        )
        st.latex(
            r"z = \frac{\sum_i w_i z_i}{\sum_i w_i}, "
            r"\qquad w_i = \mu_{\mathrm{hujan},i} "
            r"\times \mu_{\mathrm{air},i}"
        )


@st.cache_data(ttl=600, max_entries=2)
def cached_sample_submission(path: str) -> dict[str, Any]:
    return load_sample_submission(Path(path))


if mode == "Analisis satu lokasi":
    st.subheader("Input kondisi lokasi")
    st.caption(
        "Masukkan curah hujan harian dan ketinggian air yang terukur. "
        "Rentang input mengikuti batas maksimum di panel kiri."
    )
    with st.form("single_inference"):
        location = st.text_input("Nama lokasi (opsional)", placeholder="Contoh: Kelurahan Sukamaju")
        rainfall, water_level = st.columns(2)
        with rainfall:
            rain_value = st.number_input(
                "Curah hujan (mm/hari)",
                min_value=0.0,
                max_value=float(rainfall_max),
                value=min(50.0, float(rainfall_max)),
                step=1.0,
            )
        with water_level:
            water_value = st.number_input(
                "Ketinggian air (cm)",
                min_value=0.0,
                max_value=float(water_level_max),
                value=min(50.0, float(water_level_max)),
                step=1.0,
            )
        submitted = st.form_submit_button("Hitung zonasi risiko", type="primary")
    if submitted:
        result = infer_sugeno(
            rain_value, water_value, rainfall_max, water_level_max
        )
        if location.strip():
            st.caption(f"Hasil untuk **{location.strip()}**")
        display_result(result)
elif mode == "Analisis dataset bawaan":
    st.subheader("Analisis dataset curah hujan dan ketinggian air")
    st.caption(
        "Dataset bawaan mencatat curah hujan harian (mm/hari) dan ketinggian "
        "air (cm). Setiap baris dihitung menggunakan aturan Sugeno saat ini."
    )
    dataset_path = Path(__file__).resolve().parent / (
        "dataset_curah_hujan_ketinggian_air.csv"
    )
    if not dataset_path.is_file():
        st.error(f"File dataset tidak ditemukan: {dataset_path.name}")
    else:
        try:
            dataset_rows = load_flood_dataset(dataset_path)
            scored_rows = score_flood_dataset(
                dataset_rows, rainfall_max, water_level_max
            )
        except (OSError, UnicodeDecodeError, csv.Error, ValueError) as error:
            st.error(f"Dataset tidak dapat diproses: {error}")
        else:
            zone_counts = {
                zone: sum(row["Zona risiko"] == zone for row in scored_rows)
                for zone in ("Rendah", "Sedang", "Tinggi")
            }
            mean_score = sum(
                row["Skor risiko Sugeno"] for row in scored_rows
            ) / len(scored_rows)
            total_metric, mean_metric, low_metric, mid_metric, high_metric = (
                st.columns(5)
            )
            total_metric.metric("Jumlah data", f"{len(scored_rows):,}")
            mean_metric.metric("Rata-rata skor Sugeno", f"{mean_score:.2f}")
            low_metric.metric("Zona rendah", f"{zone_counts['Rendah']:,}")
            mid_metric.metric("Zona sedang", f"{zone_counts['Sedang']:,}")
            high_metric.metric("Zona tinggi", f"{zone_counts['Tinggi']:,}")
            st.dataframe(
                scored_rows,
                hide_index=True,
                alt="Seluruh data curah hujan dan ketinggian air dengan hasil skor Sugeno dan zona risiko",
            )
            st.download_button(
                "Unduh hasil analisis dataset",
                data=serialize_scored_dataset(scored_rows),
                file_name="hasil_analisis_zonasi_banjir.csv",
                mime="text/csv",
            )
elif mode == "Analisis CSV":
    st.subheader("Analisis data pengukuran dari CSV")
    st.write(
        "CSV harus memiliki dua kolom numerik: curah hujan dan ketinggian air. "
        "Nama kolom bebas dipilih setelah file diunggah."
    )
    template = "lokasi,curah_hujan_mm_hari,ketinggian_air_cm\nLokasi A,45,38\nLokasi B,120,95\n"
    st.download_button(
        "Unduh template CSV",
        data=template.encode("utf-8"),
        file_name="template_pengukuran_banjir.csv",
        mime="text/csv",
    )
    uploaded = st.file_uploader("Pilih file CSV", type=["csv"])
    if uploaded is not None:
        try:
            text = uploaded.getvalue().decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(text))
            headers = reader.fieldnames or []
            if not headers:
                st.error("CSV tidak memiliki baris header.")
            else:
                first = {name.strip().lower(): name for name in headers}
                rain_default = next(
                    (
                        first[key]
                        for key in ("curah_hujan", "curah_hujan_mm_hari", "rainfall")
                        if key in first
                    ),
                    headers[0],
                )
                water_default = next(
                    (
                        first[key]
                        for key in ("ketinggian_air", "ketinggian_air_cm", "water_level")
                        if key in first
                    ),
                    headers[min(1, len(headers) - 1)],
                )
                col_rain, col_water = st.columns(2)
                rain_col = col_rain.selectbox(
                    "Kolom curah hujan", headers, index=headers.index(rain_default)
                )
                water_col = col_water.selectbox(
                    "Kolom ketinggian air",
                    headers,
                    index=headers.index(water_default),
                )
                if rain_col == water_col:
                    st.error("Pilih kolom berbeda untuk curah hujan dan ketinggian air.")
                elif st.button("Proses data", type="primary"):
                    results = []
                    invalid_rows = []
                    for row_number, row in enumerate(reader, start=2):
                        try:
                            rain = float(row[rain_col])
                            water = float(row[water_col])
                            inference = infer_sugeno(
                                rain, water, rainfall_max, water_level_max
                            )
                        except (TypeError, ValueError, ArithmeticError) as error:
                            invalid_rows.append(f"Baris {row_number}: {error}")
                            continue
                        results.append(
                            {
                                **row,
                                "Skor risiko Sugeno": round(inference["skor"], 2),
                                "Zona risiko": inference["zona"],
                            }
                        )
                    if invalid_rows:
                        st.warning(
                            f"{len(invalid_rows)} baris dilewati karena nilai kosong, "
                            "bukan angka, atau di luar rentang."
                        )
                        st.code("\n".join(invalid_rows[:5]))
                    if results:
                        st.success(f"{len(results)} baris berhasil dihitung.")
                        st.dataframe(
                            results,
                            hide_index=True,
                            alt="Hasil perhitungan skor dan zona risiko untuk setiap lokasi",
                        )
                        output = io.StringIO()
                        writer = csv.DictWriter(output, fieldnames=list(results[0]))
                        writer.writeheader()
                        writer.writerows(results)
                        st.download_button(
                            "Unduh hasil zonasi",
                            data=output.getvalue().encode("utf-8-sig"),
                            file_name="hasil_zonasi_risiko_banjir.csv",
                            mime="text/csv",
                        )
                    elif not invalid_rows:
                        st.warning("CSV tidak berisi baris data.")
        except UnicodeDecodeError:
            st.error("File harus menggunakan encoding UTF-8.")
else:
    st.subheader("Dataset sample submission")
    st.write(
        "File ini disertakan sebagai contoh format submission Kaggle, dengan "
        "kolom ID dan probabilitas banjir."
    )
    st.info(
        "Sample submission hanya berisi `id` dan `FloodProbability`, bukan "
        "curah hujan maupun ketinggian air. File ini dapat ditinjau atau "
        "diunduh, tetapi tidak dapat menjadi input langsung untuk aturan Sugeno."
    )

    sample_path = find_sample_submission(Path(__file__).resolve().parent)
    if sample_path is None:
        st.error(
            "File sample_submission.csv tidak ditemukan. Letakkan file di folder "
            "proyek atau di dalam folder sample_submission.csv."
        )
    else:
        try:
            sample = cached_sample_submission(str(sample_path))
        except (OSError, UnicodeDecodeError, csv.Error, ValueError) as error:
            st.error(f"Sample submission tidak dapat dibaca: {error}")
        else:
            st.caption(f"Sumber file: {sample_path.name}")
            row_count, mean_value, min_value, max_value = st.columns(4)
            row_count.metric("Jumlah baris", f"{sample['row_count']:,}")
            mean_value.metric("Rata-rata probabilitas", f"{sample['mean']:.4f}")
            min_value.metric("Probabilitas minimum", f"{sample['minimum']:.4f}")
            max_value.metric("Probabilitas maksimum", f"{sample['maximum']:.4f}")
            st.dataframe(
                sample["preview"],
                hide_index=True,
                alt="Sepuluh baris pertama sample submission untuk ID dan probabilitas banjir",
            )
            st.download_button(
                "Unduh sample submission",
                data=sample["contents"],
                file_name="sample_submission.csv",
                mime="text/csv",
            )

st.divider()
st.markdown(
    """
    **Metode:** Sugeno orde-nol, operator AND berupa perkalian derajat
    keanggotaan, dan keluaran berupa rata-rata terbobot konsekuen aturan.
    Fungsi keanggotaan membagi skala menjadi Rendah, Sedang, dan Tinggi.
    Nilai konsekuen serta ambang zona adalah parameter prototipe yang perlu
    dikalibrasi dan divalidasi dengan data pengamatan setempat sebelum dipakai
    untuk keputusan operasional.
    """
)
