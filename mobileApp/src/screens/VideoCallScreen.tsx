import React, {useEffect, useState} from 'react';
import {
  Alert,
  Clipboard,
  PermissionsAndroid,
  Platform,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
  ActivityIndicator,
} from 'react-native';
import {
  Call,
  CallingState,
  ParticipantView,
  StreamCall,
  useCall,
  useCallStateHooks,
  useStreamVideoClient,
} from '@stream-io/video-react-native-sdk';
import {useLocation} from '../hooks/useLocation';

interface VideoCallScreenProps {
  /** Patient UMID for location tracking */
  patientUmid?: string;
}

const VideoCallScreen: React.FC<VideoCallScreenProps> = ({patientUmid}) => {
  const [call, setCall] = useState<Call | null>(null);
  const videoClient = useStreamVideoClient();
  const [hasPermissions, setHasPermissions] = useState(false);
  const [callId, setCallId] = useState('');
  const [isJoining, setIsJoining] = useState(false);

  // Location tracking
  const {
    location,
    error: locationError,
    permissionGranted: locationPermissionGranted,
    requestPermission: requestLocationPermission,
    startTracking,
    stopTracking,
    isTracking,
  } = useLocation();

  useEffect(() => {
    const requestPermissions = async () => {
      if (Platform.OS === 'android') {
        try {
          const granted = await PermissionsAndroid.requestMultiple([
            PermissionsAndroid.PERMISSIONS.CAMERA,
            PermissionsAndroid.PERMISSIONS.RECORD_AUDIO,
            PermissionsAndroid.PERMISSIONS.ACCESS_FINE_LOCATION,
            PermissionsAndroid.PERMISSIONS.ACCESS_COARSE_LOCATION,
          ]);

          const cameraGranted =
            granted[PermissionsAndroid.PERMISSIONS.CAMERA] === 'granted';
          const audioGranted =
            granted[PermissionsAndroid.PERMISSIONS.RECORD_AUDIO] === 'granted';

          if (cameraGranted && audioGranted) {
            console.log('[Permissions] Camera and audio granted');
            setHasPermissions(true);
          } else {
            console.log('[Permissions] Camera or audio denied');
            Alert.alert(
              'Permissions Required',
              'Camera and microphone permissions are required for video calls',
            );
          }

          // Request location permission
          const locationGranted =
            granted[PermissionsAndroid.PERMISSIONS.ACCESS_FINE_LOCATION] ===
            'granted';
          if (!locationGranted) {
            await requestLocationPermission();
          }
        } catch (err) {
          console.error('[Permissions] Error:', err);
        }
      } else {
        setHasPermissions(true);
        await requestLocationPermission();
      }
    };
    requestPermissions();
  }, [requestLocationPermission]);

  // Listen for call events to detect when others leave
  useEffect(() => {
    if (!call) return;

    const handleCallEnded = () => {
      console.log('[Call] Call ended by remote participant');
      Alert.alert('Call Ended', 'The call has been ended');
      cleanupCall();
    };

    const handleParticipantLeft = (event: any) => {
      console.log('[Call] Participant left:', event);
    };

    // Subscribe to call events
    const unsubscribeEnded = call.on('call.ended', handleCallEnded);
    const unsubscribeLeft = call.on(
      'call.session_participant_left',
      handleParticipantLeft,
    );

    return () => {
      unsubscribeEnded?.();
      unsubscribeLeft?.();
    };
  }, [call]);

  const generateCallId = () => {
    const randomId = Math.random().toString(36).substring(2, 8).toUpperCase();
    setCallId(randomId);
    console.log('[Call] Generated ID:', randomId);
  };

  const copyCallId = () => {
    if (callId) {
      Clipboard.setString(callId);
      Alert.alert('Copied!', `Call ID "${callId}" copied to clipboard`);
    }
  };

  const createOrJoinCall = async () => {
    if (!videoClient) {
      Alert.alert('Error', 'Stream client not initialized. Please restart the app.');
      return;
    }

    if (!hasPermissions) {
      Alert.alert('Error', 'Camera and microphone permissions not granted');
      return;
    }

    if (!callId.trim()) {
      Alert.alert('Error', 'Please enter or generate a Call ID');
      return;
    }

    setIsJoining(true);

    try {
      console.log('[Call] Creating call with ID:', callId.trim());
      const newCall = videoClient.call('default', callId.trim());

      console.log('[Call] Joining call...');
      await newCall.join({create: true});
      console.log('[Call] Joined successfully');

      // Wait a bit before enabling camera/microphone
      await new Promise(resolve => setTimeout(resolve, 500));

      console.log('[Call] Enabling camera...');
      await newCall.camera.enable();

      console.log('[Call] Enabling microphone...');
      await newCall.microphone.enable();

      console.log('[Call] Media enabled successfully');

      setCall(newCall);

      // Start location tracking with patient UMID
      if (locationPermissionGranted && !isTracking) {
        console.log('[Location] Starting tracking for patient:', patientUmid);
        startTracking({
          patientUmid: patientUmid ? parseInt(patientUmid, 10) : undefined,
          autoSync: true,
        });
      }
    } catch (error: any) {
      console.error('[Call] Error joining call:', error);
      Alert.alert(
        'Error',
        `Failed to join call: ${error.message || 'Unknown error'}. Please try again.`,
      );
    } finally {
      setIsJoining(false);
    }
  };

  const cleanupCall = async () => {
    if (!call) return;

    try {
      // Stop location tracking
      if (isTracking) {
        console.log('[Location] Stopping tracking');
        stopTracking();
      }

      console.log('[Call] Cleaning up call');

      // Disable media
      try {
        await call.camera.disable();
      } catch (e) {
        console.log('[Call] Camera already disabled');
      }

      try {
        await call.microphone.disable();
      } catch (e) {
        console.log('[Call] Microphone already disabled');
      }

      // Leave call
      await call.leave();
      console.log('[Call] Left successfully');
    } catch (error) {
      console.error('[Call] Error cleaning up:', error);
    } finally {
      setCall(null);
    }
  };

  const endCall = async () => {
    await cleanupCall();
  };

  if (!videoClient) {
    return (
      <View style={styles.container}>
        <ActivityIndicator size="large" color="#4CAF50" />
        <Text style={styles.loadingText}>Initializing...</Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {call ? (
        <StreamCall call={call}>
          <VideoCallUI
            endCall={endCall}
            callId={callId}
            location={location}
            locationError={locationError}
          />
        </StreamCall>
      ) : (
        <View style={styles.joinContainer}>
          <Text style={styles.title}>Arogyam Video Call</Text>

          <Text style={styles.label}>Enter Call ID:</Text>
          <TextInput
            style={styles.input}
            value={callId}
            onChangeText={setCallId}
            placeholder="Enter or generate Call ID"
            placeholderTextColor="#999"
            autoCapitalize="characters"
            editable={!isJoining}
          />

          <View style={styles.buttonRow}>
            <TouchableOpacity
              style={[styles.button, styles.secondaryButton]}
              onPress={generateCallId}
              disabled={isJoining}>
              <Text style={styles.buttonText}>Generate ID</Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={[styles.button, styles.secondaryButton]}
              onPress={copyCallId}
              disabled={!callId || isJoining}>
              <Text
                style={[styles.buttonText, !callId && styles.disabledText]}>
                Copy ID
              </Text>
            </TouchableOpacity>
          </View>

          <TouchableOpacity
            style={[
              styles.button,
              styles.primaryButton,
              (!hasPermissions || isJoining) && styles.disabledButton,
            ]}
            onPress={createOrJoinCall}
            disabled={!hasPermissions || isJoining}>
            {isJoining ? (
              <ActivityIndicator color="#fff" />
            ) : (
              <Text style={styles.buttonText}>Join Call</Text>
            )}
          </TouchableOpacity>

          <Text style={styles.hint}>
            Share the Call ID with others to join the same call
          </Text>

          {!hasPermissions && (
            <Text style={styles.errorText}>
              ⚠️ Please grant camera and microphone permissions
            </Text>
          )}
        </View>
      )}
    </View>
  );
};

const VideoCallUI = ({
  endCall,
  callId,
  location,
  locationError,
}: {
  endCall: () => void;
  callId: string;
  location: any;
  locationError: any;
}) => {
  const call = useCall();
  const {useParticipants, useCallCallingState} = useCallStateHooks();
  const participants = useParticipants();
  const callingState = useCallCallingState();

  const [isMuted, setIsMuted] = useState(false);
  const [isVideoEnabled, setIsVideoEnabled] = useState(true);

  // Debug: Log participants when they change
  useEffect(() => {
    console.log('[Participants] Count:', participants.length);
    console.log('[Participants] Calling state:', callingState);
    participants.forEach((p, index) => {
      console.log(
        `[Participant ${index}]`,
        p.userId,
        'Video:',
        p.publishedTracks.includes('video'),
        'Audio:',
        p.publishedTracks.includes('audio'),
      );
    });
  }, [participants, callingState]);

  const toggleMute = async () => {
    if (call) {
      try {
        if (isMuted) {
          await call.microphone.enable();
        } else {
          await call.microphone.disable();
        }
        setIsMuted(!isMuted);
      } catch (error) {
        console.error('[Audio] Toggle error:', error);
      }
    }
  };

  const toggleVideo = async () => {
    if (call) {
      try {
        if (isVideoEnabled) {
          await call.camera.disable();
        } else {
          await call.camera.enable();
        }
        setIsVideoEnabled(!isVideoEnabled);
      } catch (error) {
        console.error('[Video] Toggle error:', error);
      }
    }
  };

  const copyCallId = () => {
    Clipboard.setString(callId);
    Alert.alert('Copied!', `Call ID "${callId}" copied to clipboard`);
  };

  if (callingState === CallingState.LEFT) {
    return (
      <View style={styles.container}>
        <Text style={styles.statusText}>You have left the call</Text>
      </View>
    );
  }

  return (
    <View style={styles.videoContainer}>
      {/* Call ID Banner */}
      <View style={styles.callIdBanner}>
        <Text style={styles.callIdText}>Call ID: {callId}</Text>
        <TouchableOpacity onPress={copyCallId} style={styles.copyButton}>
          <Text style={styles.copyButtonText}>Copy</Text>
        </TouchableOpacity>
      </View>

      {/* Location Display */}
      {location && (
        <View style={styles.locationBanner}>
          <Text style={styles.locationTitle}>📍 Your Location</Text>
          <Text style={styles.locationText}>
            Lat: {location.latitude.toFixed(6)}
          </Text>
          <Text style={styles.locationText}>
            Lng: {location.longitude.toFixed(6)}
          </Text>
          <Text style={styles.locationAccuracy}>
            Accuracy: ±{location.accuracy.toFixed(0)}m
          </Text>
        </View>
      )}

      {/* Participants */}
      <View style={styles.participantsContainer}>
        {callingState === CallingState.JOINING && (
          <View style={styles.waitingContainer}>
            <ActivityIndicator size="large" color="#fff" />
            <Text style={styles.waitingText}>Joining call...</Text>
          </View>
        )}

        {callingState === CallingState.JOINED && participants.length > 0 ? (
          participants.map(participant => (
            <ParticipantView
              key={participant.sessionId}
              participant={participant}
              style={styles.participantView}
            />
          ))
        ) : callingState === CallingState.JOINED ? (
          <View style={styles.waitingContainer}>
            <Text style={styles.waitingText}>
              Waiting for other participants...
            </Text>
            <Text style={styles.waitingSubtext}>
              Share Call ID: {callId}
            </Text>
          </View>
        ) : null}
      </View>

      {/* Controls */}
      <View style={styles.controls}>
        <TouchableOpacity
          style={[styles.controlButton, isMuted && styles.controlButtonActive]}
          onPress={toggleMute}>
          <Text style={styles.controlButtonText}>
            {isMuted ? 'UNMUTE' : 'MUTE'}
          </Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={[
            styles.controlButton,
            !isVideoEnabled && styles.controlButtonActive,
          ]}
          onPress={toggleVideo}>
          <Text style={styles.controlButtonText}>
            {isVideoEnabled ? 'STOP VIDEO' : 'START VIDEO'}
          </Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={[styles.controlButton, styles.endCallButton]}
          onPress={endCall}>
          <Text style={styles.controlButtonText}>END</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    marginTop: 16,
    fontSize: 16,
    color: '#666',
  },
  joinContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
    width: '100%',
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 40,
  },
  label: {
    fontSize: 16,
    color: '#666',
    alignSelf: 'flex-start',
    marginBottom: 8,
    marginLeft: 4,
  },
  input: {
    width: '100%',
    height: 50,
    borderWidth: 2,
    borderColor: '#ddd',
    borderRadius: 8,
    paddingHorizontal: 16,
    fontSize: 18,
    backgroundColor: '#fff',
    marginBottom: 16,
    color: '#333',
  },
  buttonRow: {
    flexDirection: 'row',
    width: '100%',
    justifyContent: 'space-between',
    marginBottom: 16,
  },
  button: {
    paddingVertical: 14,
    paddingHorizontal: 24,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: 50,
  },
  primaryButton: {
    backgroundColor: '#4CAF50',
    width: '100%',
    marginBottom: 16,
  },
  secondaryButton: {
    backgroundColor: '#2196F3',
    flex: 1,
    marginHorizontal: 4,
  },
  disabledButton: {
    backgroundColor: '#ccc',
  },
  buttonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  disabledText: {
    color: '#999',
  },
  hint: {
    fontSize: 14,
    color: '#999',
    textAlign: 'center',
    marginTop: 8,
  },
  errorText: {
    fontSize: 14,
    color: '#f44336',
    textAlign: 'center',
    marginTop: 16,
    paddingHorizontal: 20,
  },
  videoContainer: {
    flex: 1,
    width: '100%',
    backgroundColor: '#000',
  },
  callIdBanner: {
    position: 'absolute',
    top: 40,
    left: 20,
    right: 20,
    backgroundColor: 'rgba(0,0,0,0.7)',
    padding: 12,
    borderRadius: 8,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    zIndex: 10,
  },
  callIdText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  copyButton: {
    backgroundColor: '#2196F3',
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 4,
  },
  copyButtonText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '600',
  },
  locationBanner: {
    position: 'absolute',
    top: 100,
    left: 20,
    backgroundColor: 'rgba(76, 175, 80, 0.85)',
    padding: 10,
    borderRadius: 8,
    zIndex: 10,
    minWidth: 200,
  },
  locationTitle: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '700',
    marginBottom: 4,
  },
  locationText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: '500',
  },
  locationAccuracy: {
    color: '#e0e0e0',
    fontSize: 11,
    fontStyle: 'italic',
    marginTop: 2,
  },
  locationError: {
    color: '#ffcdd2',
    fontSize: 12,
  },
  participantsContainer: {
    flex: 1,
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'center',
    alignItems: 'center',
  },
  participantView: {
    width: '50%',
    height: '50%',
  },
  waitingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  waitingText: {
    color: '#fff',
    fontSize: 18,
    fontWeight: '600',
    marginBottom: 8,
    marginTop: 16,
  },
  waitingSubtext: {
    color: '#ccc',
    fontSize: 14,
  },
  statusText: {
    color: '#333',
    fontSize: 18,
    textAlign: 'center',
  },
  controls: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    padding: 16,
    backgroundColor: 'rgba(0,0,0,0.8)',
  },
  controlButton: {
    backgroundColor: '#555',
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderRadius: 8,
    marginHorizontal: 4,
    minWidth: 80,
    alignItems: 'center',
  },
  controlButtonActive: {
    backgroundColor: '#2196F3',
  },
  endCallButton: {
    backgroundColor: '#f44336',
  },
  controlButtonText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: '600',
  },
});

export default VideoCallScreen;
