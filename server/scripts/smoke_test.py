#!/usr/bin/env python3
"""
UMID Health API Smoke Test Script
Comprehensive testing of all API endpoints.

Usage:
    python scripts/smoke_test.py [--base-url http://localhost:8000] [--verbose]
"""

import requests
import base64
import json
import sys
import argparse
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any
from dataclasses import dataclass
from enum import Enum


class Color:
    """ANSI color codes for terminal output."""
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    END = "\033[0m"


class TestResult(Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    SKIP = "SKIP"


@dataclass
class TestCase:
    name: str
    result: TestResult
    status_code: Optional[int] = None
    response_time_ms: Optional[float] = None
    error: Optional[str] = None
    data: Optional[Dict] = None


class SmokeTestRunner:
    def __init__(self, base_url: str = "http://localhost:8000", verbose: bool = False):
        self.base_url = base_url.rstrip("/")
        self.verbose = verbose
        self.results: list[TestCase] = []
        self.session = requests.Session()
        
        # Test credentials
        self.credentials = {
            "super_admin": ("9999999999", "admin123"),
            "admin": ("8888880001", "admin123"),
            "doctor": ("9700000001", "doctor123"),
            "org_user": ("8104030064", "org123"),
        }
        
        # Cached IDs from responses
        self.cached = {
            "migrant_id": None,
            "migrant_umid": None,
            "consultation_id": None,
            "organisation_id": None,
            "district_id": None,
            "geofence_id": None,
            "alert_id": None,
            "user_id": None,
        }
    
    def _get_auth_header(self, role: str) -> Dict[str, str]:
        """Get Basic Auth header for specified role."""
        phone, password = self.credentials[role]
        credentials = base64.b64encode(f"{phone}:{password}".encode()).decode()
        return {"Authorization": f"Basic {credentials}"}
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        role: str = "super_admin",
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        expected_status: int = 200,
    ) -> Tuple[Optional[Dict], int, float]:
        """Make an API request and return response, status code, and response time."""
        url = f"{self.base_url}{endpoint}"
        headers = self._get_auth_header(role)
        headers["Content-Type"] = "application/json"
        
        start = datetime.now()
        try:
            response = self.session.request(
                method=method,
                url=url,
                headers=headers,
                json=data,
                params=params,
                timeout=30,
            )
            elapsed = (datetime.now() - start).total_seconds() * 1000
            
            try:
                json_data = response.json()
            except:
                json_data = None
            
            return json_data, response.status_code, elapsed
        except requests.exceptions.RequestException as e:
            elapsed = (datetime.now() - start).total_seconds() * 1000
            return None, 0, elapsed
    
    def _run_test(
        self,
        name: str,
        method: str,
        endpoint: str,
        role: str = "super_admin",
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        expected_status: int = 200,
        extract_field: Optional[str] = None,
        cache_key: Optional[str] = None,
    ) -> TestCase:
        """Run a single test case."""
        response, status, elapsed = self._make_request(
            method, endpoint, role, data, params, expected_status
        )
        
        if status == expected_status:
            result = TestResult.PASS
            error = None
            
            # Extract and cache values if needed
            if extract_field and response and cache_key:
                if isinstance(response, list) and len(response) > 0:
                    self.cached[cache_key] = response[0].get(extract_field)
                elif isinstance(response, dict):
                    self.cached[cache_key] = response.get(extract_field)
        else:
            result = TestResult.FAIL
            error = f"Expected {expected_status}, got {status}"
            if response and isinstance(response, dict) and "detail" in response:
                error += f" - {response['detail']}"
        
        test_case = TestCase(
            name=name,
            result=result,
            status_code=status,
            response_time_ms=elapsed,
            error=error,
            data=response if self.verbose else None,
        )
        
        self.results.append(test_case)
        self._print_result(test_case)
        
        return test_case
    
    def _print_result(self, test: TestCase):
        """Print test result with color."""
        if test.result == TestResult.PASS:
            status = f"{Color.GREEN}✓ PASS{Color.END}"
        elif test.result == TestResult.FAIL:
            status = f"{Color.RED}✗ FAIL{Color.END}"
        else:
            status = f"{Color.YELLOW}○ SKIP{Color.END}"
        
        time_str = f"{test.response_time_ms:.0f}ms" if test.response_time_ms else "N/A"
        
        print(f"  {status} {test.name} ({time_str})")
        
        if test.error and test.result == TestResult.FAIL:
            print(f"       {Color.RED}└─ {test.error}{Color.END}")
        
        if self.verbose and test.data:
            print(f"       {Color.CYAN}└─ Response: {json.dumps(test.data, indent=2)[:500]}{Color.END}")
    
    def _print_section(self, title: str):
        """Print section header."""
        print(f"\n{Color.BOLD}{Color.BLUE}{'='*60}{Color.END}")
        print(f"{Color.BOLD}{Color.BLUE}{title}{Color.END}")
        print(f"{Color.BOLD}{Color.BLUE}{'='*60}{Color.END}")
    
    # =========================================================================
    # TEST SECTIONS
    # =========================================================================
    
    def test_health_checks(self):
        """Test health check endpoints."""
        self._print_section("🏥 Health Check Endpoints")
        
        self._run_test("Basic health check", "GET", "/health")
        self._run_test("Detailed health check", "GET", "/health/detailed")
        self._run_test("Root endpoint", "GET", "/")
    
    def test_authentication(self):
        """Test authentication for all roles."""
        self._print_section("🔐 Authentication Tests")
        
        self._run_test("SuperAdmin auth", "GET", "/users/me", role="super_admin")
        self._run_test("Admin auth", "GET", "/users/me", role="admin")
        self._run_test("Doctor auth", "GET", "/users/me", role="doctor")
        self._run_test("OrgUser auth", "GET", "/users/me", role="org_user")
        
        # Test invalid auth
        self.session.headers["Authorization"] = "Basic " + base64.b64encode(b"invalid:wrong").decode()
        response, status, _ = self._make_request("GET", "/users/me")
        self.results.append(TestCase(
            name="Invalid credentials rejected",
            result=TestResult.PASS if status == 401 else TestResult.FAIL,
            status_code=status,
        ))
        print(f"  {'✓ PASS' if status == 401 else '✗ FAIL'} Invalid credentials rejected")
    
    def test_districts(self):
        """Test district endpoints."""
        self._print_section("📍 District Endpoints")
        
        self._run_test(
            "List all districts",
            "GET", "/districts",
            extract_field="id",
            cache_key="district_id"
        )
        
        if self.cached["district_id"]:
            self._run_test(
                "Get district by ID",
                "GET", f"/districts/{self.cached['district_id']}"
            )
    
    def test_users(self):
        """Test user management endpoints."""
        self._print_section("👤 User Management Endpoints")
        
        self._run_test("List users", "GET", "/users")
        self._run_test(
            "Get current user",
            "GET", "/users/me",
            extract_field="id",
            cache_key="user_id"
        )
        
        # Create test user
        test_user = {
            "phone": "9999888877",
            "password": "test123",
            "full_name": "Smoke Test User",
            "role": "doctor",
            "district_id": str(self.cached["district_id"]) if self.cached["district_id"] else None,
        }
        
        if self.cached["district_id"]:
            self._run_test(
                "Create user",
                "POST", "/users",
                data=test_user,
                expected_status=200  # May fail if user exists
            )
    
    def test_organisations(self):
        """Test organisation endpoints."""
        self._print_section("🏢 Organisation Endpoints")
        
        self._run_test(
            "List organisations",
            "GET", "/organisations",
            extract_field="id",
            cache_key="organisation_id"
        )
        
        if self.cached["organisation_id"]:
            self._run_test(
                "Get organisation by ID",
                "GET", f"/organisations/{self.cached['organisation_id']}"
            )
            self._run_test(
                "Get organisation migrants",
                "GET", f"/organisations/{self.cached['organisation_id']}/migrants"
            )
    
    def test_migrants(self):
        """Test migrant endpoints."""
        self._print_section("👷 Migrant Endpoints")
        
        self._run_test(
            "List migrants",
            "GET", "/migrants",
            extract_field="id",
            cache_key="migrant_id"
        )
        
        # Try known UMID
        response, status, _ = self._make_request("GET", "/migrants/by-umid/UMID-9928-6330-9491")
        if status == 200 and response:
            self.cached["migrant_umid"] = response.get("umid")
            self.cached["migrant_id"] = response.get("id")
        
        self._run_test("Get migrant by UMID", "GET", "/migrants/by-umid/UMID-9928-6330-9491")
        
        if self.cached["migrant_id"]:
            self._run_test(
                "Get migrant by ID",
                "GET", f"/migrants/{self.cached['migrant_id']}"
            )
            self._run_test(
                "Get migrant location history",
                "GET", f"/migrants/{self.cached['migrant_id']}/locations"
            )
    
    def test_consultations(self):
        """Test consultation endpoints."""
        self._print_section("🩺 Consultation Endpoints")
        
        self._run_test(
            "List consultations",
            "GET", "/consultations",
            role="doctor",
            extract_field="id",
            cache_key="consultation_id"
        )
        
        if self.cached["migrant_id"]:
            self._run_test(
                "Get migrant consultation history",
                "GET", f"/consultations/migrant/{self.cached['migrant_id']}/history",
                role="doctor"
            )
        
        # Create consultation
        if self.cached["migrant_id"]:
            new_consultation = {
                "migrant_id": str(self.cached["migrant_id"]),
                "consultation_type": "in_person",
                "symptoms": "Test symptoms: fever, headache, body ache",
                "diagnosis": "Common cold - test consultation",
                "notes": "Smoke test consultation",
            }
            self._run_test(
                "Create consultation",
                "POST", "/consultations",
                role="doctor",
                data=new_consultation,
                extract_field="id",
                cache_key="consultation_id"
            )
        
        if self.cached["consultation_id"]:
            self._run_test(
                "Get consultation by ID",
                "GET", f"/consultations/{self.cached['consultation_id']}",
                role="doctor"
            )
            self._run_test(
                "Analyze consultation symptoms",
                "POST", f"/consultations/{self.cached['consultation_id']}/analyze",
                role="doctor"
            )
    
    def test_geofences(self):
        """Test geofence endpoints."""
        self._print_section("📍 Geofence Endpoints")
        
        self._run_test(
            "List active geofences",
            "GET", "/geofences/active"
        )
        
        if self.cached["migrant_id"]:
            self._run_test(
                "Get migrant's active geofence",
                "GET", f"/geofences/migrant/{self.cached['migrant_id']}/active",
                extract_field="id",
                cache_key="geofence_id"
            )
        
        if self.cached["geofence_id"]:
            self._run_test(
                "Get geofence by ID",
                "GET", f"/geofences/{self.cached['geofence_id']}"
            )
    
    def test_alerts(self):
        """Test alert endpoints."""
        self._print_section("🚨 Alert Endpoints")
        
        self._run_test(
            "List all alerts",
            "GET", "/alerts",
            extract_field="id",
            cache_key="alert_id"
        )
        self._run_test(
            "List active alerts",
            "GET", "/alerts/active"
        )
        
        if self.cached["alert_id"]:
            self._run_test(
                "Get alert by ID",
                "GET", f"/alerts/{self.cached['alert_id']}"
            )
    
    def test_locations(self):
        """Test location tracking endpoints."""
        self._print_section("📌 Location Tracking Endpoints")
        
        if self.cached["migrant_id"]:
            # Submit location
            location_data = {
                "migrant_id": str(self.cached["migrant_id"]),
                "latitude": 9.9312,
                "longitude": 76.2673,
                "accuracy": 10.0,
            }
            self._run_test(
                "Submit location",
                "POST", "/locations",
                data=location_data
            )
            
            self._run_test(
                "Get migrant locations",
                "GET", f"/locations/migrant/{self.cached['migrant_id']}"
            )
    
    def test_compliance(self):
        """Test compliance endpoints."""
        self._print_section("📋 Compliance Endpoints")
        
        self._run_test("List compliance rules", "GET", "/compliance/rules")
        self._run_test("List all violations", "GET", "/compliance/violations")
        
        if self.cached["organisation_id"]:
            self._run_test(
                "Run compliance audit",
                "POST", f"/compliance/audit/{self.cached['organisation_id']}"
            )
            self._run_test(
                "Get organisation compliance",
                "GET", f"/compliance/organisation/{self.cached['organisation_id']}"
            )
            self._run_test(
                "Get organisation violations",
                "GET", f"/compliance/organisation/{self.cached['organisation_id']}/violations"
            )
    
    def test_analytics(self):
        """Test analytics endpoints."""
        self._print_section("📊 Analytics Endpoints")
        
        self._run_test("Get dashboard stats", "GET", "/analytics/dashboard")
        self._run_test("Get disease distribution", "GET", "/analytics/diseases")
        self._run_test("Get district stats", "GET", "/analytics/districts")
    
    def test_inference(self):
        """Test inference engine endpoints."""
        self._print_section("🧠 Inference Engine Endpoints")
        
        self._run_test("Inference health check", "GET", "/inference/health", role="doctor")
        
        # Test symptom analysis
        symptoms_data = {
            "symptoms": "High fever, severe headache, joint pain, rash on body. Patient reports dengue-like symptoms.",
            "location": "Kochi"
        }
        self._run_test(
            "Analyze symptoms",
            "POST", "/inference/analyze-symptoms",
            role="doctor",
            data=symptoms_data
        )
        
        # Test outbreak assessment
        outbreak_data = {
            "disease": "Dengue",
            "location": "Thiruvananthapuram",
            "case_count": 50,
            "time_period_days": 7
        }
        self._run_test(
            "Assess outbreak risk",
            "POST", "/inference/assess-outbreak",
            role="doctor",
            data=outbreak_data
        )
    
    def test_notifications(self):
        """Test notification endpoints."""
        self._print_section("📱 Notification Endpoints")
        
        self._run_test("Notification status", "GET", "/notifications/status")
        
        if self.cached["migrant_id"]:
            self._run_test(
                "Send registration notification",
                "POST", f"/notifications/migrant/{self.cached['migrant_id']}/registration",
                role="doctor"
            )
        
        # Test direct notification (may fail if not configured)
        direct_notif = {
            "phone_number": "9999999999",
            "message": "Smoke test notification"
        }
        self._run_test(
            "Send direct notification",
            "POST", "/notifications/send",
            data=direct_notif,
            expected_status=200  # May return success even if WhatsApp not configured
        )
    
    def test_error_handling(self):
        """Test error handling."""
        self._print_section("⚠️ Error Handling Tests")
        
        # 404 tests
        self._run_test(
            "Get non-existent migrant (404)",
            "GET", "/migrants/00000000-0000-0000-0000-000000000000",
            expected_status=404
        )
        self._run_test(
            "Get non-existent organisation (404)",
            "GET", "/organisations/00000000-0000-0000-0000-000000000000",
            expected_status=404
        )
        
        # Access control tests
        self._run_test(
            "OrgUser cannot list users (403)",
            "GET", "/users",
            role="org_user",
            expected_status=403
        )
    
    def run_all_tests(self):
        """Run all smoke tests."""
        start_time = datetime.now()
        
        print(f"\n{Color.BOLD}{Color.CYAN}╔══════════════════════════════════════════════════════════╗{Color.END}")
        print(f"{Color.BOLD}{Color.CYAN}║           UMID Health API - Smoke Test Suite             ║{Color.END}")
        print(f"{Color.BOLD}{Color.CYAN}╚══════════════════════════════════════════════════════════╝{Color.END}")
        print(f"\n{Color.CYAN}Base URL: {self.base_url}{Color.END}")
        print(f"{Color.CYAN}Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}{Color.END}")
        
        # Run all test sections
        self.test_health_checks()
        self.test_authentication()
        self.test_districts()
        self.test_users()
        self.test_organisations()
        self.test_migrants()
        self.test_consultations()
        self.test_geofences()
        self.test_alerts()
        self.test_locations()
        self.test_compliance()
        self.test_analytics()
        self.test_inference()
        self.test_notifications()
        self.test_error_handling()
        
        # Summary
        elapsed = (datetime.now() - start_time).total_seconds()
        passed = sum(1 for r in self.results if r.result == TestResult.PASS)
        failed = sum(1 for r in self.results if r.result == TestResult.FAIL)
        skipped = sum(1 for r in self.results if r.result == TestResult.SKIP)
        total = len(self.results)
        
        print(f"\n{Color.BOLD}{Color.BLUE}{'='*60}{Color.END}")
        print(f"{Color.BOLD}📊 TEST SUMMARY{Color.END}")
        print(f"{Color.BOLD}{Color.BLUE}{'='*60}{Color.END}")
        print(f"\n  Total Tests: {total}")
        print(f"  {Color.GREEN}✓ Passed: {passed}{Color.END}")
        print(f"  {Color.RED}✗ Failed: {failed}{Color.END}")
        print(f"  {Color.YELLOW}○ Skipped: {skipped}{Color.END}")
        print(f"\n  Pass Rate: {Color.GREEN if passed == total else Color.YELLOW}{(passed/total)*100:.1f}%{Color.END}")
        print(f"  Total Time: {elapsed:.2f}s")
        
        # Failed tests detail
        if failed > 0:
            print(f"\n{Color.RED}{Color.BOLD}Failed Tests:{Color.END}")
            for r in self.results:
                if r.result == TestResult.FAIL:
                    print(f"  {Color.RED}✗ {r.name}: {r.error}{Color.END}")
        
        print(f"\n{Color.CYAN}Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Color.END}\n")
        
        # Return exit code
        return 0 if failed == 0 else 1


def main():
    parser = argparse.ArgumentParser(description="UMID Health API Smoke Test")
    parser.add_argument(
        "--base-url",
        default="http://localhost:8000",
        help="Base URL of the API (default: http://localhost:8000)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show detailed response data"
    )
    args = parser.parse_args()
    
    runner = SmokeTestRunner(base_url=args.base_url, verbose=args.verbose)
    exit_code = runner.run_all_tests()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

