# Two-Phone Video Call Setup

## Quick Reference

**Backend IP:** `172.16.88.106:8000`
**Call IDs:** Now dynamically generated or entered by users! 🎉

## Building for Multiple Devices

### For Phone 1 (user-1) - Already configured ✓
```bash
cd arogyamApp
npm run android
```

### For Phone 2 (user-2) - Change user ID first!

1. Edit `src/streamConfig.js` line 15:
   ```javascript
   const USER_ID = 'user-2';  // Change from 'user-1' to 'user-2'
   ```

2. Build and install:
   ```bash
   # If both phones are connected, specify target device:
   adb devices  # List connected devices
   npx react-native run-android --deviceId=DEVICE_ID_HERE
   ```

## Important Notes

- **Both phones must be on the same WiFi network as your computer**
- **Each device must have a different user ID** (user-1, user-2, etc.)
- If you change your computer's IP, update `BACKEND_URL` in `src/streamConfig.js`

## Testing the Video Call - NEW WORKFLOW! 🚀

### Method 1: Generate Call ID (Recommended)

1. Open the app on **Phone 1**
2. Tap **"Generate ID"** → You'll see something like "ABC123"
3. Tap **"Copy ID"** to copy it to clipboard
4. Share the Call ID with Phone 2 (via text, WhatsApp, etc.)
5. Tap **"Join Call"** on Phone 1
6. On **Phone 2**, paste or type the same Call ID "ABC123"
7. Tap **"Join Call"** on Phone 2
8. Both phones are now connected! 🎉

### Method 2: Enter Same Call ID Manually

1. Both phones agree on a Call ID (e.g., "MEETING1")
2. Both enter "MEETING1" in the Call ID field
3. Both tap "Join Call"
4. Connected!

### During the Call

- The Call ID is displayed at the top of the video call screen
- You can tap "Copy" next to the Call ID to share it with others
- Multiple people can join the same call using the same Call ID

## Troubleshooting

### Can't connect to backend
- Verify both phones are on the same WiFi as your computer
- Check your computer's firewall isn't blocking port 8000
- Test backend access from phone browser: `http://172.16.88.106:8000/health`

### Call doesn't connect
- Make sure both apps are using the **exact same Call ID** (case-insensitive)
- Check backend logs for token generation errors
- Verify both devices have **different user IDs** (user-1 vs user-2)
- Ensure permissions (camera/microphone) are granted on both devices

### Video quality is poor
- Check WiFi signal strength on both devices
- Ensure backend has good network connection
- Video quality auto-adjusts based on network conditions
