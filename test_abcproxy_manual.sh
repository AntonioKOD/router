#!/bin/bash
# Manual test script for ABCProxy connection

echo "Testing ABCProxy connection manually..."
echo ""

# Test 1: Check if proxy server is reachable
echo "1. Testing if proxy server is reachable..."
echo "   Server: 57b2c51da2f87012.abcproxy.vip:7980"
nc -zv 57b2c51da2f87012.abcproxy.vip 7980 2>&1 | head -1
echo ""

# Test 2: Try curl with proxy
echo "2. Testing with curl (this will show more details)..."
echo "   Connection string: http://abc5617084_pi4b-zone-duration-region-US-session-5g709oa6-sessTime-1440:02192718@57b2c51da2f87012.abcproxy.vip:7980"
echo ""
curl -v --proxy http://abc5617084_pi4b-zone-duration-region-US-session-5g709oa6-sessTime-1440:02192718@57b2c51da2f87012.abcproxy.vip:7980 \
  --proxy-insecure \
  https://api.ipify.org?format=json 2>&1 | head -30
echo ""

echo "3. If curl shows 'Connection reset' or 'Connection refused':"
echo "   - Your IP needs to be whitelisted in ABCProxy dashboard"
echo "   - Check ABCProxy dashboard → IP Whitelist → Add your current IP"
echo "   - Your current IP: $(curl -s https://api.ipify.org)"
echo ""
