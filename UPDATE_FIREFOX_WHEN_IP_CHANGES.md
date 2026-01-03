# Updating Firefox When Router Changes IP

## The Problem

When you change the target IP on the router machine, the **username changes** (it includes session ID and location info), but Firefox on the other machine is still using the old username. This causes Firefox to not work with the new IP.

## Solution: Update Firefox Credentials

Every time you change the target IP on the router, you need to update Firefox on the other machine with the new username.

---

## Quick Steps

### Step 1: Get New Credentials from Router Machine

On **Machine A** (router), run:
```bash
python3 router.py target <NEW_IP> --keep-alive
```

**Copy the new username** from the output:
```
👤 Username (Full Connection String):
   user_70b29b,country_US,region_louisiana,city_neworleans,session_NEW_SESSION_ID
```

### Step 2: Update Firefox on Other Machine

On **Machine B** (Firefox), update the username:

#### Method 1: Update via Firefox Password Manager (Easiest)

1. **Open Firefox Password Manager:**
   - Type in address bar: `about:logins`
   - Or: Firefox → Settings → Privacy & Security → Saved Logins

2. **Find the proxy entry:**
   - Search for your proxy server (e.g., `portal.anyip.io`)
   - Click on the entry

3. **Edit the username:**
   - Click "Edit" or the pencil icon
   - Replace the username with the **new username** from Step 1
   - **Password stays the same** (don't change it)
   - Click "Save"

4. **Restart Firefox** (or just refresh a page)

#### Method 2: Update via about:config

1. **Open Firefox config:**
   - Type in address bar: `about:config`
   - Click "Accept the Risk and Continue"

2. **Update username:**
   - Search for: `network.proxy.username`
   - Double-click the value
   - Paste the **new username** from Step 1
   - Press Enter

3. **Restart Firefox**

#### Method 3: Update user.js File (Advanced)

1. **Find Firefox profile:**
   - **Windows:** `%APPDATA%\Mozilla\Firefox\Profiles\`
   - **macOS:** `~/Library/Application Support/Firefox/Profiles/`
   - **Linux:** `~/.mozilla/firefox/`

2. **Open profile folder** (usually ends with `.default-release`)

3. **Edit `user.js` file:**
   - Find the line: `user_pref("network.proxy.username", "OLD_USERNAME");`
   - Replace `OLD_USERNAME` with the **new username** from Step 1
   - Save the file

4. **Restart Firefox**

#### Method 4: Delete and Re-enter (If others don't work)

1. **Delete old credentials:**
   - Go to: `about:logins`
   - Find proxy entry
   - Delete it

2. **Visit a website:**
   - Go to: `https://ipinfo.io/json`
   - Firefox will prompt for credentials

3. **Enter new credentials:**
   - **Username:** New username from Step 1
   - **Password:** Same password (doesn't change)
   - ✅ Check "Remember password"
   - Click OK

---

## Automated Solution: Create Update Script

You can create a simple script to make this easier:

### On Router Machine (Machine A)

Create a file `get_firefox_credentials.sh`:

```bash
#!/bin/bash
# Get current Firefox credentials from router

python3 router.py status | grep -A 1 "Username" | tail -1 | sed 's/^[[:space:]]*//'
```

Make it executable:
```bash
chmod +x get_firefox_credentials.sh
```

Usage:
```bash
./get_firefox_credentials.sh
```

This outputs just the username you need to copy.

### On Firefox Machine (Machine B)

Create a file `update_firefox_username.sh`:

```bash
#!/bin/bash
# Update Firefox proxy username
# Usage: ./update_firefox_username.sh "new_username_here"

NEW_USERNAME="$1"

if [ -z "$NEW_USERNAME" ]; then
    echo "Usage: $0 'new_username'"
    exit 1
fi

# Find Firefox profile
PROFILE_DIR=$(find ~/Library/Application\ Support/Firefox/Profiles -name "*.default-release" -type d | head -1)

if [ -z "$PROFILE_DIR" ]; then
    echo "Firefox profile not found"
    exit 1
fi

USER_JS="$PROFILE_DIR/user.js"

# Update username in user.js
if [ -f "$USER_JS" ]; then
    # Remove old username line
    sed -i '' "/network.proxy.username/d" "$USER_JS"
    # Add new username
    echo "user_pref(\"network.proxy.username\", \"$NEW_USERNAME\");" >> "$USER_JS"
    echo "✅ Updated Firefox username"
    echo "💡 Restart Firefox for changes to take effect"
else
    echo "user.js not found. Creating it..."
    echo "user_pref(\"network.proxy.username\", \"$NEW_USERNAME\");" > "$USER_JS"
    echo "✅ Created user.js with new username"
    echo "💡 Restart Firefox for changes to take effect"
fi
```

Make it executable:
```bash
chmod +x update_firefox_username.sh
```

Usage:
```bash
# Copy new username from router machine, then:
./update_firefox_username.sh "user_70b29b,country_US,region_louisiana,city_neworleans,session_NEW_ID"
```

---

## Workflow Example

**When you want to change IP:**

1. **On Router Machine (Machine A):**
   ```bash
   python3 router.py target 8.8.8.8 --keep-alive
   ```
   Copy the new username from output

2. **On Firefox Machine (Machine B):**
   - Go to: `about:logins`
   - Find proxy entry
   - Edit username → Paste new username → Save
   - Restart Firefox (or refresh page)

3. **Verify:**
   - Visit: `https://ipinfo.io/json`
   - Check if IP matches new target

---

## Important Notes

### What Changes vs What Stays the Same

**Changes when IP changes:**
- ✅ **Username** (includes new session ID and location)
- ✅ **Session ID** (part of username)

**Stays the same:**
- ✅ **Password** (your AnyIP.io password)
- ✅ **Proxy Server** (e.g., `portal.anyip.io`)
- ✅ **Port** (usually `1080`)

### Quick Reference

**Get new credentials:**
```bash
# On router machine
python3 router.py target <IP> --keep-alive
# Copy the username from output
```

**Update Firefox:**
```bash
# On Firefox machine
# Method 1: about:logins → Edit username
# Method 2: about:config → network.proxy.username → Update value
# Method 3: Edit user.js file directly
```

---

## Troubleshooting

### Firefox Still Using Old IP

1. **Check current username:**
   - Go to: `about:config`
   - Search: `network.proxy.username`
   - Verify it matches the new username from router

2. **Clear Firefox cache:**
   - Settings → Privacy & Security → Clear Data
   - Check "Cookies and Site Data"
   - Click "Clear"

3. **Restart Firefox completely:**
   - Quit Firefox (not just close window)
   - Reopen Firefox

### Username Not Updating

1. **Check if user.js is being read:**
   - Firefox might be using `prefs.js` instead
   - Try Method 2 (about:config) instead

2. **Check Firefox profile:**
   - Make sure you're editing the correct profile
   - Check: `about:profiles` in Firefox

3. **Manual update:**
   - Use Method 4 (delete and re-enter)
   - This always works

---

## Pro Tip: Use a Proxy Extension

If updating manually is too tedious, consider using a proxy extension like **FoxyProxy**:

1. **Install FoxyProxy** in Firefox
2. **Configure it** with your proxy server
3. **When IP changes:**
   - Just update the username in FoxyProxy settings
   - Much easier than editing Firefox config files

This makes updates much faster!

