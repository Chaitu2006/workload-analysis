import os
from datetime import datetime
from flask import (
    Flask,
    jsonify,
    render_template,
    request,
    send_file,
)
from werkzeug.utils import secure_filename

from config import Config
from services.ai_narrative import generate_narrative_report
from services.data_processor import (
    allowed_file,
    analyze_workload,
    load_and_validate_dataframe,
)
from services.database import (
    delete_dataset,
    delete_report,
    get_active_dataset,
    get_report_by_id,
    init_db,
    list_datasets,
    list_reports,
    save_dataset,
    save_report,
    set_active_dataset,
)
from services.pdf_generator import generate_pdf_report


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(os.path.dirname(app.config["DATABASE_PATH"]), exist_ok=True)
    init_db(app.config["DATABASE_PATH"])

    # ------------------------------------------------------------------
    # Frontend Page Routes
    # ------------------------------------------------------------------
    @app.route("/")
    def home():
        return render_template("index.html", active_page="home")

    @app.route("/dashboard")
    def dashboard_page():
        return render_template("dashboard.html", active_page="dashboard")

    @app.route("/upload")
    def upload_page():
        return render_template("upload.html", active_page="upload")

    @app.route("/analysis")
    def analysis_page():
        return render_template("analysis.html", active_page="analysis")

    @app.route("/narrative")
    def narrative_page():
        return render_template("narrative.html", active_page="narrative")

    @app.route("/reports")
    def reports_page():
        return render_template("reports.html", active_page="reports")

    # ------------------------------------------------------------------
    # API Routes: Status & Dataset Management
    # ------------------------------------------------------------------
    @app.route("/api/status", methods=["GET"])
    def api_status():
        db_path = app.config["DATABASE_PATH"]
        active_ds = get_active_dataset(db_path)
        datasets = list_datasets(db_path)
        reports = list_reports(db_path)
        return jsonify(
            {
                "has_active_dataset": active_ds is not None,
                "active_dataset": (
                    {
                        "id": active_ds["id"],
                        "filename": active_ds["filename"],
                        "uploaded_at": active_ds["uploaded_at"],
                        "row_count": active_ds["row_count"],
                    }
                    if active_ds
                    else None
                ),
                "dataset_count": len(datasets),
                "report_count": len(reports),
                "configured_keys": {
                    "hf_api": bool(app.config.get("HF_API_TOKEN")),
                    "openai": bool(app.config.get("OPENAI_API_KEY")),
                    "gemini": bool(app.config.get("GEMINI_API_KEY")),
                },
            }
        )

    @app.route("/api/upload", methods=["POST"])
    def api_upload():
        if "file" not in request.files:
            return jsonify({"success": False, "errors": ["No file part in the request."]}), 400

        file = request.files["file"]
        if not file or not file.filename:
            return jsonify({"success": False, "errors": ["Please select a CSV or Excel file."]}), 400

        filename = secure_filename(file.filename)
        if not allowed_file(filename, app.config["ALLOWED_EXTENSIONS"]):
            return (
                jsonify(
                    {
                        "success": False,
                        "errors": [
                            "Invalid file type. Only .csv, .xlsx, and .xls files are supported."
                        ],
                    }
                ),
                400,
            )

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved_path = os.path.join(app.config["UPLOAD_FOLDER"], f"{timestamp}_{filename}")
        file.save(saved_path)

        clean_df, errors = load_and_validate_dataframe(saved_path, filename)
        if errors:
            if os.path.exists(saved_path):
                os.remove(saved_path)
            return jsonify({"success": False, "errors": errors}), 400

        records = clean_df.to_dict(orient="records")
        analysis = analyze_workload(records)
        dataset_id = save_dataset(
            db_path=app.config["DATABASE_PATH"],
            filename=filename,
            source_type="upload",
            records=records,
            summary=analysis["summary"],
        )

        return jsonify(
            {
                "success": True,
                "message": f"Dataset '{filename}' validated and saved ({len(records)} departments).",
                "dataset_id": dataset_id,
                "filename": filename,
                "records": records,
                "analysis": analysis,
            }
        )

    @app.route("/api/load-sample", methods=["POST"])
    def api_load_sample():
        sample_path = app.config["SAMPLE_DATA_PATH"]
        if not os.path.exists(sample_path):
            return (
                jsonify({"success": False, "errors": ["Sample dataset file not found."]}),
                404,
            )

        clean_df, errors = load_and_validate_dataframe(sample_path, "sample_workload.csv")
        if errors:
            return jsonify({"success": False, "errors": errors}), 400

        records = clean_df.to_dict(orient="records")
        analysis = analyze_workload(records)
        dataset_id = save_dataset(
            db_path=app.config["DATABASE_PATH"],
            filename="sample_workload.csv",
            source_type="sample",
            records=records,
            summary=analysis["summary"],
        )

        return jsonify(
            {
                "success": True,
                "message": "Sample public service workload dataset loaded and activated.",
                "dataset_id": dataset_id,
                "filename": "sample_workload.csv",
                "records": records,
                "analysis": analysis,
            }
        )

    @app.route("/api/download-sample", methods=["GET"])
    def api_download_sample():
        sample_path = app.config["SAMPLE_DATA_PATH"]
        return send_file(
            sample_path,
            mimetype="text/csv",
            as_attachment=True,
            download_name="sample_workload.csv",
        )

    @app.route("/api/datasets", methods=["GET"])
    def api_datasets():
        datasets = list_datasets(app.config["DATABASE_PATH"])
        return jsonify({"datasets": datasets})

    @app.route("/api/datasets/<int:dataset_id>/activate", methods=["POST"])
    def api_activate_dataset(dataset_id: int):
        ok = set_active_dataset(app.config["DATABASE_PATH"], dataset_id)
        if not ok:
            return jsonify({"success": False, "error": "Dataset not found."}), 404
        return jsonify({"success": True, "message": "Active dataset updated."})

    @app.route("/api/datasets/<int:dataset_id>", methods=["DELETE"])
    def api_delete_dataset(dataset_id: int):
        ok = delete_dataset(app.config["DATABASE_PATH"], dataset_id)
        if not ok:
            return jsonify({"success": False, "error": "Dataset not found."}), 404
        return jsonify({"success": True, "message": "Dataset removed."})

    # ------------------------------------------------------------------
    # API Routes: Dashboard & Workload Analysis
    # ------------------------------------------------------------------
    @app.route("/api/dashboard", methods=["GET"])
    @app.route("/api/analysis", methods=["GET"])
    def api_analysis():
        active_ds = get_active_dataset(app.config["DATABASE_PATH"])
        if not active_ds:
            return jsonify({"has_data": False, "dataset": None})

        analysis = analyze_workload(active_ds["records"])
        analysis["dataset"] = {
            "id": active_ds["id"],
            "filename": active_ds["filename"],
            "source_type": active_ds["source_type"],
            "uploaded_at": active_ds["uploaded_at"],
            "row_count": active_ds["row_count"],
        }
        analysis["records"] = active_ds["records"]
        return jsonify(analysis)

    # ------------------------------------------------------------------
    # API Routes: AI Narrative & Report Generation
    # ------------------------------------------------------------------
    @app.route("/api/narrative", methods=["POST"])
    def api_narrative():
        db_path = app.config["DATABASE_PATH"]
        active_ds = get_active_dataset(db_path)
        if not active_ds:
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "No active dataset found. Please upload a CSV/Excel file or load the sample dataset first.",
                    }
                ),
                400,
            )

        payload = request.get_json(silent=True) or {}
        tone = payload.get("tone", "executive")
        engine = payload.get("engine", "local_nlg")
        custom_focus = payload.get("custom_focus", "")
        save_to_history = payload.get("save_report", True)
        title = (
            payload.get("title", "").strip()
            or f"Workload Narrative Report — {active_ds['filename']}"
        )

        # Merge optional request-level API key/model with server .env defaults
        api_key = payload.get("api_key", "").strip()
        if not api_key:
            if engine == "hf_api":
                api_key = app.config.get("HF_API_TOKEN", "")
            elif engine == "openai":
                api_key = app.config.get("OPENAI_API_KEY", "")
            elif engine == "gemini":
                api_key = app.config.get("GEMINI_API_KEY", "")

        creds = {
            "api_key": api_key,
            "hf_model": payload.get("model_id") or app.config.get("HF_MODEL_ID"),
            "openai_model": payload.get("model_id") or app.config.get("OPENAI_MODEL"),
            "gemini_model": payload.get("model_id") or app.config.get("GEMINI_MODEL"),
        }

        analysis = analyze_workload(active_ds["records"])
        narrative = generate_narrative_report(
            analysis=analysis,
            tone=tone,
            engine=engine,
            custom_focus=custom_focus,
            api_credentials=creds,
        )

        report_id = None
        if save_to_history:
            report_id = save_report(
                db_path=db_path,
                dataset_id=active_ds["id"],
                dataset_name=active_ds["filename"],
                title=title,
                tone=tone,
                ai_engine=narrative["engine_used"],
                narrative_summary=narrative["executive_summary"],
                narrative_data=narrative,
                metrics_data=analysis,
            )

        return jsonify(
            {
                "success": True,
                "report_id": report_id,
                "dataset": {
                    "id": active_ds["id"],
                    "filename": active_ds["filename"],
                    "uploaded_at": active_ds["uploaded_at"],
                },
                "narrative": narrative,
                "analysis": analysis,
            }
        )

    @app.route("/api/reports", methods=["GET"])
    def api_reports_list():
        reports = list_reports(app.config["DATABASE_PATH"])
        return jsonify({"reports": reports})

    @app.route("/api/reports/<int:report_id>", methods=["GET"])
    def api_report_detail(report_id: int):
        report = get_report_by_id(app.config["DATABASE_PATH"], report_id)
        if not report:
            return jsonify({"success": False, "error": "Report not found."}), 404
        return jsonify({"success": True, "report": report})

    @app.route("/api/reports/<int:report_id>", methods=["DELETE"])
    def api_report_delete(report_id: int):
        ok = delete_report(app.config["DATABASE_PATH"], report_id)
        if not ok:
            return jsonify({"success": False, "error": "Report not found."}), 404
        return jsonify({"success": True, "message": "Report deleted from history."})

    @app.route("/api/reports/<int:report_id>/pdf", methods=["GET"])
    def api_report_pdf(report_id: int):
        report = get_report_by_id(app.config["DATABASE_PATH"], report_id)
        if not report:
            return jsonify({"success": False, "error": "Report not found."}), 404

        pdf_buffer = generate_pdf_report(report)
        safe_name = f"workload_report_{report_id}.pdf"
        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=safe_name,
        )

    @app.route("/api/reports/active/pdf", methods=["GET"])
    def api_active_dataset_pdf():
        db_path = app.config["DATABASE_PATH"]
        active_ds = get_active_dataset(db_path)
        if not active_ds:
            return (
                jsonify({"success": False, "error": "No active dataset available."}),
                404,
            )

        analysis = analyze_workload(active_ds["records"])
        narrative = generate_narrative_report(analysis=analysis, tone="executive")
        report_id = save_report(
            db_path=db_path,
            dataset_id=active_ds["id"],
            dataset_name=active_ds["filename"],
            title=f"Workload Report — {active_ds['filename']}",
            tone="executive",
            ai_engine=narrative["engine_used"],
            narrative_summary=narrative["executive_summary"],
            narrative_data=narrative,
            metrics_data=analysis,
        )
        report = get_report_by_id(db_path, report_id)
        pdf_buffer = generate_pdf_report(report)
        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"workload_report_{report_id}.pdf",
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
