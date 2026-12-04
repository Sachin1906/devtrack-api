import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import CriticalIssue, Issue, LowPriorityIssue, Reporter
from .storage import next_id, read_records, write_records


def _json_body(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("Request body must be valid JSON")
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object")
    return payload


def _integer(value, field):
    if isinstance(value, bool):
        raise ValueError(f"{field} must be an integer")
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be an integer")
    if parsed < 1 or str(parsed) != str(value).strip():
        raise ValueError(f"{field} must be a positive integer")
    return parsed


def _records(filename):
    try:
        return read_records(filename), None
    except RuntimeError as exc:
        return None, JsonResponse({"error": str(exc)}, status=500)


@csrf_exempt
def reporters(request):
    records, error = _records("reporters.json")
    if error:
        return error
    if request.method == "GET":
        reporter_id = request.GET.get("id")
        if reporter_id is None:
            return JsonResponse(records, safe=False)
        try:
            reporter_id = _integer(reporter_id, "id")
        except ValueError as exc:
            return JsonResponse({"error": str(exc)}, status=400)
        for reporter in records:
            if reporter["id"] == reporter_id:
                return JsonResponse(reporter)
        return JsonResponse({"error": "Reporter not found"}, status=404)

    if request.method == "POST":
        try:
            data = _json_body(request)
            reporter_id = _integer(data["id"], "id") if "id" in data else next_id(records)
            if any(item.get("id") == reporter_id for item in records):
                return JsonResponse({"error": "Reporter ID already exists"}, status=400)
            reporter = Reporter(reporter_id, data.get("name"), data.get("email"), data.get("team"))
            reporter.validate()
        except KeyError as exc:
            return JsonResponse({"error": f"Missing required field: {exc.args[0]}"}, status=400)
        except ValueError as exc:
            return JsonResponse({"error": str(exc)}, status=400)
        result = reporter.to_dict()
        records.append(result)
        try:
            write_records("reporters.json", records)
        except OSError as exc:
            return JsonResponse({"error": f"Could not save reporter: {exc}"}, status=500)
        return JsonResponse(result, status=201)

    return JsonResponse({"error": "Method not allowed"}, status=405)


@csrf_exempt
def issues(request):
    records, error = _records("issues.json")
    if error:
        return error
    if request.method == "GET":
        issue_id = request.GET.get("id")
        status = request.GET.get("status")
        if issue_id is not None:
            try:
                issue_id = _integer(issue_id, "id")
            except ValueError as exc:
                return JsonResponse({"error": str(exc)}, status=400)
            for issue in records:
                if issue["id"] == issue_id:
                    return JsonResponse(issue)
            return JsonResponse({"error": "Issue not found"}, status=404)
        if status is not None:
            if status not in Issue.STATUSES:
                return JsonResponse({"error": "Invalid status filter"}, status=400)
            records = [issue for issue in records if issue.get("status") == status]
        return JsonResponse(records, safe=False)

    if request.method == "POST":
        try:
            data = _json_body(request)
            issue_id = _integer(data["id"], "id") if "id" in data else next_id(records)
            reporter_id = _integer(data.get("reporter_id"), "reporter_id")
            if any(item.get("id") == issue_id for item in records):
                return JsonResponse({"error": "Issue ID already exists"}, status=400)
            reporter_records, reporter_error = _records("reporters.json")
            if reporter_error:
                return reporter_error
            if not any(item.get("id") == reporter_id for item in reporter_records):
                return JsonResponse({"error": "Reporter not found"}, status=400)
            issue_args = (issue_id, data.get("title"), data.get("description", ""),
                          data.get("status"), data.get("priority"), reporter_id)
            priority = data.get("priority")
            if priority == "critical":
                issue = CriticalIssue(*issue_args)
            elif priority == "low":
                issue = LowPriorityIssue(*issue_args)
            else:
                issue = Issue(*issue_args)
            issue.validate()
        except KeyError as exc:
            return JsonResponse({"error": f"Missing required field: {exc.args[0]}"}, status=400)
        except ValueError as exc:
            return JsonResponse({"error": str(exc)}, status=400)
        result = issue.to_dict()
        result["message"] = issue.describe()
        records.append(issue.to_dict())
        try:
            write_records("issues.json", records)
        except OSError as exc:
            return JsonResponse({"error": f"Could not save issue: {exc}"}, status=500)
        return JsonResponse(result, status=201)

    return JsonResponse({"error": "Method not allowed"}, status=405)
