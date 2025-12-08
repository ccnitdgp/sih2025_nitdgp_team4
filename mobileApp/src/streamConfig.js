import { StreamVideoClient } from '@stream-io/video-react-native-sdk';

// Your Stream API key (safe to use in the client)
const API_KEY = 'djh59qqxckt3';

// Backend URL configuration
// - For Android emulator: use 10.0.2.2
// - For real device on same WiFi: use your computer's local IP (e.g., 192.168.x.x)
const BACKEND_URL = 'http://172.16.88.106:8081';

// IMPORTANT: This must match the user_id encoded inside the token
// returned by your backend / dev token generator.
// Change this to a unique ID for each device (e.g., 'user-1', 'user-2')
const USER_ID = 'user-1';

// IMPORTANT:
//  - Do NOT put your Stream secret in this file or anywhere in the app.
//  - For production you must create a small backend that signs user tokens with your secret.
//
const tokenProvider = async () => {
  console.log('[Stream] Fetching token for user:', USER_ID);

  try {
    const response = await fetch(
      `${BACKEND_URL}/stream/video/token?user_id=${encodeURIComponent(
        USER_ID,
      )}`,
      {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      },
    );

    if (!response.ok) {
      const errorText = await response.text();
      console.error('[Stream] Token fetch failed:', errorText);
      throw new Error(`Failed to fetch Stream token: ${response.status}`);
    }

    const data = await response.json();
    if (!data.token) {
      throw new Error('Stream token missing in backend response');
    }

    console.log('[Stream] Token fetched successfully');
    return data.token;
  } catch (error) {
    console.error('[Stream] Token provider error:', error);
    throw error;
  }
};

const user = {
  id: USER_ID,
  name: `User ${USER_ID}`,
  image: `https://getstream.io/random_png/?id=${USER_ID}&name=${USER_ID}`,
};

// Create the Stream Video client
const client = new StreamVideoClient({
  apiKey: API_KEY,
  user,
  tokenProvider,
});

console.log('[Stream] StreamVideoClient created for user:', USER_ID);

export default client;
