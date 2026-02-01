#!/bin/bash
# Test script for builtin component deletion protection

echo "=== Testing Builtin Component Deletion Protection ==="
echo ""

# Check if backend is running
echo "1. Checking if backend is running..."
if ! curl -s http://localhost:8000/api/components > /dev/null; then
    echo "❌ Backend is not running. Please start it with:"
    echo "   uvicorn backend.app.main:app --reload"
    exit 1
fi
echo "✅ Backend is running"
echo ""

# Get builtin component ID
echo "2. Getting builtin component ID (static_data)..."
BUILTIN_ID=$(curl -s http://localhost:8000/api/components | jq -r '.[] | select(.code=="static_data") | .id')
if [ -z "$BUILTIN_ID" ]; then
    echo "❌ Builtin component 'static_data' not found"
    exit 1
fi
echo "✅ Found builtin component: $BUILTIN_ID"
echo ""

# Try to delete builtin component
echo "3. Attempting to delete builtin component..."
HTTP_CODE=$(curl -s -o /tmp/delete_response.json -w "%{http_code}" -X DELETE "http://localhost:8000/api/components/${BUILTIN_ID}")
RESPONSE=$(cat /tmp/delete_response.json)

if [ "$HTTP_CODE" = "403" ]; then
    echo "✅ Deletion blocked with 403 Forbidden"
    echo "   Response: $RESPONSE"
else
    echo "❌ Expected 403, got $HTTP_CODE"
    echo "   Response: $RESPONSE"
    exit 1
fi
echo ""

# Verify component still exists
echo "4. Verifying component still exists..."
STILL_EXISTS=$(curl -s http://localhost:8000/api/components | jq -r '.[] | select(.code=="static_data") | .id')
if [ "$STILL_EXISTS" = "$BUILTIN_ID" ]; then
    echo "✅ Component still exists (not deleted)"
else
    echo "❌ Component was deleted!"
    exit 1
fi
echo ""

# Get builtin category ID
echo "5. Getting builtin category ID (data)..."
BUILTIN_CAT_ID=$(curl -s "http://localhost:8000/api/components/categories?type=scenario" | jq -r '.[] | select(.code=="data") | .id')
if [ -z "$BUILTIN_CAT_ID" ]; then
    echo "❌ Builtin category 'data' not found"
    exit 1
fi
echo "✅ Found builtin category: $BUILTIN_CAT_ID"
echo ""

# Try to delete builtin category
echo "6. Attempting to delete builtin category..."
HTTP_CODE=$(curl -s -o /tmp/delete_cat_response.json -w "%{http_code}" -X DELETE "http://localhost:8000/api/components/categories/${BUILTIN_CAT_ID}")
RESPONSE=$(cat /tmp/delete_cat_response.json)

if [ "$HTTP_CODE" = "403" ]; then
    echo "✅ Deletion blocked with 403 Forbidden"
    echo "   Response: $RESPONSE"
else
    echo "❌ Expected 403, got $HTTP_CODE"
    echo "   Response: $RESPONSE"
    exit 1
fi
echo ""

# Verify category still exists
echo "7. Verifying category still exists..."
STILL_EXISTS=$(curl -s "http://localhost:8000/api/components/categories?type=scenario" | jq -r '.[] | select(.code=="data") | .id')
if [ "$STILL_EXISTS" = "$BUILTIN_CAT_ID" ]; then
    echo "✅ Category still exists (not deleted)"
else
    echo "❌ Category was deleted!"
    exit 1
fi
echo ""

echo "=== All Tests Passed! ==="
echo ""
echo "Summary:"
echo "  ✅ Builtin components cannot be deleted (403 Forbidden)"
echo "  ✅ Builtin categories cannot be deleted (403 Forbidden)"
echo "  ✅ Components and categories remain in database after deletion attempts"
