#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════════
# UMID Health API - Smoke Test Script
# Comprehensive testing of all API endpoints using curl
# ═══════════════════════════════════════════════════════════════════════════════

set -o pipefail

# Configuration
BASE_URL="${1:-http://localhost:8000}"
VERBOSE="${2:-false}"

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# Counters
PASSED=0
FAILED=0
SKIPPED=0

# Credentials (Base64 encoded)
SUPER_ADMIN_AUTH=$(echo -n "9999999999:admin123" | base64)
ADMIN_AUTH=$(echo -n "8888880001:admin123" | base64)
DOCTOR_AUTH=$(echo -n "9700000001:doctor123" | base64)
ORG_USER_AUTH=$(echo -n "8104030064:org123" | base64)

# Cached IDs (UMID will be fetched dynamically)
MIGRANT_ID=""
MIGRANT_UMID=""
CONSULTATION_ID=""
ORGANISATION_ID=""
DISTRICT_ID=""
GEOFENCE_ID=""
ALERT_ID=""

# ═══════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

print_header() {
    echo -e "\n${BOLD}${BLUE}════════════════════════════════════════════════════════════${NC}"
    echo -e "${BOLD}${BLUE}$1${NC}"
    echo -e "${BOLD}${BLUE}════════════════════════════════════════════════════════════${NC}"
}

print_result() {
    local name="$1"
    local status="$2"
    local expected="$3"
    local time="$4"
    local response="$5"
    
    if [ "$status" -eq "$expected" ]; then
        echo -e "  ${GREEN}✓ PASS${NC} $name (${time}ms) [HTTP $status]"
        ((PASSED++))
        return 0
    else
        echo -e "  ${RED}✗ FAIL${NC} $name (${time}ms) [HTTP $status, expected $expected]"
        if [ "$VERBOSE" = "true" ] && [ -n "$response" ]; then
            echo -e "       ${RED}└─ Response: ${response:0:200}${NC}"
        fi
        ((FAILED++))
        return 1
    fi
}

run_test() {
    local name="$1"
    local method="$2"
    local endpoint="$3"
    local auth="$4"
    local expected="${5:-200}"
    local data="$6"
    
    local url="${BASE_URL}${endpoint}"
    local start_time=$(python3 -c "import time; print(int(time.time()*1000))")
    
    local curl_opts="-s -w '%{http_code}' -o /tmp/response.json"
    curl_opts="$curl_opts -H 'Authorization: Basic $auth'"
    curl_opts="$curl_opts -H 'Content-Type: application/json'"
    
    if [ -n "$data" ]; then
        status=$(eval curl $curl_opts -X "$method" -d "'$data'" "'$url'" 2>/dev/null)
    else
        status=$(eval curl $curl_opts -X "$method" "'$url'" 2>/dev/null)
    fi
    
    local end_time=$(python3 -c "import time; print(int(time.time()*1000))")
    local elapsed=$((end_time - start_time))
    
    # Remove quotes from status
    status=$(echo "$status" | tr -d "'")
    
    local response=$(cat /tmp/response.json 2>/dev/null)
    
    print_result "$name" "${status:-0}" "$expected" "$elapsed" "$response"
    
    # Export response for extraction
    echo "$response" > /tmp/last_response.json
}

extract_id() {
    local field="$1"
    python3 -c "
import json
try:
    with open('/tmp/last_response.json') as f:
        data = json.load(f)
        if isinstance(data, list) and len(data) > 0:
            print(data[0].get('$field', ''))
        elif isinstance(data, dict):
            print(data.get('$field', ''))
except:
    print('')
" 2>/dev/null
}

# ═══════════════════════════════════════════════════════════════════════════════
# TEST SECTIONS
# ═══════════════════════════════════════════════════════════════════════════════

test_health_checks() {
    print_header "🏥 Health Check Endpoints"
    
    run_test "Basic health check" "GET" "/health" "$SUPER_ADMIN_AUTH" 200
    run_test "Detailed health check" "GET" "/health/detailed" "$SUPER_ADMIN_AUTH" 200
    run_test "Root endpoint" "GET" "/" "$SUPER_ADMIN_AUTH" 200
    run_test "OpenAPI schema" "GET" "/openapi.json" "$SUPER_ADMIN_AUTH" 200
}

test_authentication() {
    print_header "🔐 Authentication Tests"
    
    # Test auth by accessing protected endpoints
    run_test "SuperAdmin auth (list users)" "GET" "/users" "$SUPER_ADMIN_AUTH" 200
    run_test "Admin auth (list migrants)" "GET" "/migrants?limit=1" "$ADMIN_AUTH" 200
    run_test "Doctor auth (list consultations)" "GET" "/consultations?limit=1" "$DOCTOR_AUTH" 200
    run_test "OrgUser auth (list orgs)" "GET" "/organisations?limit=1" "$ORG_USER_AUTH" 200
    
    # Invalid auth
    INVALID_AUTH=$(echo -n "invalid:wrong" | base64)
    run_test "Invalid credentials rejected" "GET" "/users" "$INVALID_AUTH" 401
}

test_districts() {
    print_header "📍 District Endpoints"
    
    run_test "List all districts" "GET" "/districts" "$SUPER_ADMIN_AUTH" 200
    DISTRICT_ID=$(extract_id "id")
    
    if [ -n "$DISTRICT_ID" ]; then
        run_test "Get district by ID" "GET" "/districts/$DISTRICT_ID" "$SUPER_ADMIN_AUTH" 200
    fi
}

test_users() {
    print_header "👤 User Management Endpoints"
    
    run_test "List users" "GET" "/users" "$SUPER_ADMIN_AUTH" 200
    run_test "List doctors" "GET" "/users?role=doctor" "$SUPER_ADMIN_AUTH" 200
    run_test "List admins" "GET" "/users?role=admin" "$SUPER_ADMIN_AUTH" 200
}

test_organisations() {
    print_header "🏢 Organisation Endpoints"
    
    run_test "List organisations" "GET" "/organisations" "$SUPER_ADMIN_AUTH" 200
    ORGANISATION_ID=$(extract_id "id")
    
    if [ -n "$ORGANISATION_ID" ]; then
        run_test "Get organisation by ID" "GET" "/organisations/$ORGANISATION_ID" "$SUPER_ADMIN_AUTH" 200
        run_test "Get organisation migrants" "GET" "/organisations/$ORGANISATION_ID/migrants" "$SUPER_ADMIN_AUTH" 200
    fi
}

test_migrants() {
    print_header "👷 Migrant Endpoints"
    
    run_test "List migrants" "GET" "/migrants" "$SUPER_ADMIN_AUTH" 200
    MIGRANT_ID=$(extract_id "id")
    MIGRANT_UMID=$(python3 -c "import json; data=json.load(open('/tmp/last_response.json')); print(data[0]['umid'] if data else '')" 2>/dev/null)
    
    if [ -n "$MIGRANT_UMID" ]; then
        run_test "Get migrant by UMID" "GET" "/migrants/by-umid/$MIGRANT_UMID" "$SUPER_ADMIN_AUTH" 200
        MIGRANT_ID=$(extract_id "id")
    fi
    
    if [ -n "$MIGRANT_ID" ]; then
        run_test "Get migrant by ID" "GET" "/migrants/$MIGRANT_ID" "$SUPER_ADMIN_AUTH" 200
        run_test "Get migrant location history" "GET" "/locations/migrant/$MIGRANT_ID" "$SUPER_ADMIN_AUTH" 200
        run_test "Get migrant latest location" "GET" "/locations/migrant/$MIGRANT_ID/latest" "$SUPER_ADMIN_AUTH" 200
    fi
    
    run_test "List quarantined migrants" "GET" "/migrants?is_quarantined=true" "$SUPER_ADMIN_AUTH" 200
}

test_consultations() {
    print_header "🩺 Consultation Endpoints"
    
    run_test "List consultations (doctor)" "GET" "/consultations" "$DOCTOR_AUTH" 200
    CONSULTATION_ID=$(extract_id "id")
    
    if [ -n "$MIGRANT_ID" ]; then
        run_test "Get migrant consultation history" "GET" "/consultations/migrant/$MIGRANT_ID/history" "$DOCTOR_AUTH" 200
    fi
    
    # Create consultation
    if [ -n "$MIGRANT_ID" ]; then
        CONSULT_DATA="{\"migrant_id\":\"$MIGRANT_ID\",\"consultation_type\":\"in_person\",\"symptoms\":\"Smoke test: fever, cough, fatigue\",\"diagnosis\":\"Common cold - smoke test\"}"
        run_test "Create consultation" "POST" "/consultations" "$DOCTOR_AUTH" 200 "$CONSULT_DATA"
        CONSULTATION_ID=$(extract_id "id")
    fi
    
    if [ -n "$CONSULTATION_ID" ]; then
        run_test "Get consultation by ID" "GET" "/consultations/$CONSULTATION_ID" "$DOCTOR_AUTH" 200
        run_test "Analyze consultation symptoms" "POST" "/consultations/$CONSULTATION_ID/analyze" "$DOCTOR_AUTH" 200
    fi
}

test_geofences() {
    print_header "📍 Geofence Endpoints"
    
    run_test "List geofences" "GET" "/geofences" "$SUPER_ADMIN_AUTH" 200
    GEOFENCE_ID=$(extract_id "id")
    
    if [ -n "$MIGRANT_ID" ]; then
        run_test "Get migrant active geofence" "GET" "/geofences/migrant/$MIGRANT_ID/active" "$SUPER_ADMIN_AUTH" 200
        GEOFENCE_ID=$(extract_id "id")
    fi
    
    if [ -n "$GEOFENCE_ID" ]; then
        run_test "Get geofence by ID" "GET" "/geofences/$GEOFENCE_ID" "$SUPER_ADMIN_AUTH" 200
    fi
}

test_alerts() {
    print_header "🚨 Alert Endpoints"
    
    run_test "List all alerts" "GET" "/alerts" "$SUPER_ADMIN_AUTH" 200
    ALERT_ID=$(extract_id "id")
    
    run_test "List active alerts" "GET" "/alerts/active" "$SUPER_ADMIN_AUTH" 200
    
    if [ -n "$ALERT_ID" ]; then
        run_test "Get alert by ID" "GET" "/alerts/$ALERT_ID" "$SUPER_ADMIN_AUTH" 200
    fi
}

test_locations() {
    print_header "📌 Location Tracking Endpoints"
    
    if [ -n "$MIGRANT_ID" ]; then
        # Submit location
        LOCATION_DATA="{\"migrant_id\":\"$MIGRANT_ID\",\"latitude\":9.9312,\"longitude\":76.2673,\"accuracy\":10.0}"
        run_test "Submit location" "POST" "/locations" "$SUPER_ADMIN_AUTH" 200 "$LOCATION_DATA"
        
        run_test "Get migrant locations" "GET" "/locations/migrant/$MIGRANT_ID" "$SUPER_ADMIN_AUTH" 200
    fi
}

test_compliance() {
    print_header "📋 Compliance Endpoints"
    
    run_test "List compliance rules" "GET" "/compliance/rules" "$SUPER_ADMIN_AUTH" 200
    run_test "List all violations" "GET" "/compliance/violations" "$SUPER_ADMIN_AUTH" 200
    run_test "Get compliance summary" "GET" "/compliance/summary" "$SUPER_ADMIN_AUTH" 200
    
    if [ -n "$ORGANISATION_ID" ]; then
        run_test "Run compliance audit" "POST" "/compliance/audit/$ORGANISATION_ID" "$SUPER_ADMIN_AUTH" 200
        run_test "Get organisation compliance" "GET" "/compliance/organisations/$ORGANISATION_ID" "$SUPER_ADMIN_AUTH" 200
    fi
}

test_analytics() {
    print_header "📊 Analytics Endpoints"
    
    run_test "Get dashboard stats" "GET" "/analytics/dashboard" "$SUPER_ADMIN_AUTH" 200
    run_test "Get disease distribution" "GET" "/analytics/diseases" "$SUPER_ADMIN_AUTH" 200
    run_test "Get district stats" "GET" "/analytics/districts" "$SUPER_ADMIN_AUTH" 200
}

test_inference() {
    print_header "🧠 Inference Engine Endpoints"
    
    run_test "Inference health check" "GET" "/inference/health" "$DOCTOR_AUTH" 200
    
    # Symptom analysis
    SYMPTOM_DATA='{"symptoms":"High fever, severe headache, joint pain, dengue symptoms","location":"Kochi"}'
    run_test "Analyze symptoms" "POST" "/inference/analyze-symptoms" "$DOCTOR_AUTH" 200 "$SYMPTOM_DATA"
    
    # Outbreak assessment
    OUTBREAK_DATA='{"disease":"Dengue","location":"Thiruvananthapuram","case_count":50,"time_period_days":7}'
    run_test "Assess outbreak risk" "POST" "/inference/assess-outbreak" "$DOCTOR_AUTH" 200 "$OUTBREAK_DATA"
    
    run_test "Initialize inference engine" "POST" "/inference/initialize" "$DOCTOR_AUTH" 200
}

test_notifications() {
    print_header "📱 Notification Endpoints"
    
    run_test "Notification status" "GET" "/notifications/status" "$SUPER_ADMIN_AUTH" 200
    
    if [ -n "$MIGRANT_ID" ]; then
        run_test "Send registration notification" "POST" "/notifications/migrant/$MIGRANT_ID/registration" "$DOCTOR_AUTH" 200
    fi
    
    # Note: Direct notification may fail if WhatsApp not configured (expected behavior)
    # Skipping to avoid false failures when WhatsApp is not set up
}

test_error_handling() {
    print_header "⚠️ Error Handling Tests"
    
    # 404 tests
    run_test "Non-existent migrant (404)" "GET" "/migrants/00000000-0000-0000-0000-000000000000" "$SUPER_ADMIN_AUTH" 404
    run_test "Non-existent organisation (404)" "GET" "/organisations/00000000-0000-0000-0000-000000000000" "$SUPER_ADMIN_AUTH" 404
    
    # 403 tests
    run_test "OrgUser cannot list users (403)" "GET" "/users" "$ORG_USER_AUTH" 403
}

# ═══════════════════════════════════════════════════════════════════════════════
# MAIN EXECUTION
# ═══════════════════════════════════════════════════════════════════════════════

main() {
    START_TIME=$(date +%s)
    
    echo -e "\n${BOLD}${CYAN}╔══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BOLD}${CYAN}║           UMID Health API - Smoke Test Suite             ║${NC}"
    echo -e "${BOLD}${CYAN}╚══════════════════════════════════════════════════════════╝${NC}"
    echo -e "\n${CYAN}Base URL: $BASE_URL${NC}"
    echo -e "${CYAN}Started: $(date '+%Y-%m-%d %H:%M:%S')${NC}"
    echo -e "${CYAN}Verbose: $VERBOSE${NC}"
    
    # Run all test sections
    test_health_checks
    test_authentication
    test_districts
    test_users
    test_organisations
    test_migrants
    test_consultations
    test_geofences
    test_alerts
    test_locations
    test_compliance
    test_analytics
    test_inference
    test_notifications
    test_error_handling
    
    # Summary
    END_TIME=$(date +%s)
    ELAPSED=$((END_TIME - START_TIME))
    TOTAL=$((PASSED + FAILED + SKIPPED))
    
    if [ $TOTAL -gt 0 ]; then
        PASS_RATE=$((PASSED * 100 / TOTAL))
    else
        PASS_RATE=0
    fi
    
    echo -e "\n${BOLD}${BLUE}════════════════════════════════════════════════════════════${NC}"
    echo -e "${BOLD}📊 TEST SUMMARY${NC}"
    echo -e "${BOLD}${BLUE}════════════════════════════════════════════════════════════${NC}"
    echo -e "\n  Total Tests: $TOTAL"
    echo -e "  ${GREEN}✓ Passed: $PASSED${NC}"
    echo -e "  ${RED}✗ Failed: $FAILED${NC}"
    echo -e "  ${YELLOW}○ Skipped: $SKIPPED${NC}"
    echo -e "\n  Pass Rate: ${PASS_RATE}%"
    echo -e "  Total Time: ${ELAPSED}s"
    echo -e "\n${CYAN}Completed: $(date '+%Y-%m-%d %H:%M:%S')${NC}\n"
    
    # Cleanup
    rm -f /tmp/response.json /tmp/last_response.json
    
    # Exit code
    if [ $FAILED -gt 0 ]; then
        exit 1
    else
        exit 0
    fi
}

# Check for help
if [ "$1" = "-h" ] || [ "$1" = "--help" ]; then
    echo "Usage: $0 [BASE_URL] [VERBOSE]"
    echo ""
    echo "Arguments:"
    echo "  BASE_URL   Base URL of the API (default: http://localhost:8000)"
    echo "  VERBOSE    Show detailed responses: true/false (default: false)"
    echo ""
    echo "Examples:"
    echo "  $0                                    # Test localhost:8000"
    echo "  $0 http://api.example.com            # Test custom URL"
    echo "  $0 http://localhost:8000 true        # Verbose mode"
    exit 0
fi

main

