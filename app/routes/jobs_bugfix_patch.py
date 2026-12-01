import json

from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, send_from_directory, url_for
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Resume, SavedJob
from app.routes.jobs import USER_JOBS_CACHE

jobs_bp = Blueprint("jobs", __name__)

USER_JOBS_CACHE = {}
VALID_STATUSES = {"Saved", "Applied", "Interview", "Offer", "Rejected"}


def _is_json_request():
    return request.is_json or request.headers.get("Accept") == "application/json" or request.headers.get("X-Requested-With") == "XMLHttpRequest"


@jobs_bp.route("/remove-saved-job/<int:id>", methods=["POST"])
@login_required
def remove_saved_job(id):
    job = db.session.get(SavedJob, id)
    if job and job.user_id == current_user.id:
        db.session.delete(job)
        db.session.commit()
        if _is_json_request():
            return jsonify({"success": True, "saved": False, "id": id, "message": "Job removed from saved list."})
        flash("Job removed from saved list.")
        return redirect(url_for("jobs.saved_jobs"))

    if _is_json_request():
        return jsonify({"success": False, "error": "Job not found or unauthorized"}), 404
    flash("Job not found or you do not have permission to remove it.", "danger")
    return redirect(url_for("jobs.saved_jobs"))


@jobs_bp.route("/update-job-status/<int:id>", methods=["POST"])
@login_required
def update_job_status(id):
    job = db.session.get(SavedJob, id)
    if not job or job.user_id != current_user.id:
        if _is_json_request():
            return jsonify({"success": False, "error": "Job not found or unauthorized"}), 404
        flash("Job not found or you do not have permission to update it.", "danger")
        return redirect(url_for("jobs.saved_jobs"))

    raw_status = request.json.get("status") if request.is_json and request.json else request.form.get("status", "Saved")
    new_status = str(raw_status).strip().title()
    if new_status not in VALID_STATUSES:
        if _is_json_request():
            return jsonify({"success": False, "error": "Invalid job status"}), 400
        flash("Invalid job status.", "danger")
        return redirect(request.referrer or url_for("jobs.saved_jobs"))

    job.status = new_status
    if new_status == "Applied":
        job.applied_date = job.applied_date or __import__("datetime").datetime.utcnow()
    db.session.commit()

    if _is_json_request():
        return jsonify({"success": True, "id": id, "status": new_status, "message": f"Status updated to {new_status}"})
    flash(f"Updated status for '{job.job_title}' to '{new_status}'.")
    return redirect(request.referrer or url_for("jobs.saved_jobs"))
