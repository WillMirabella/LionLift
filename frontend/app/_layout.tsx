import { Stack } from 'expo-router';
import { installAuthFetch } from '../api/session';

// Sends the sign-in token with every request to the backend
installAuthFetch();

// Extremely helpful documentation on adding authentication to this:
// https://docs.expo.dev/router/advanced/authentication/

export default function Root() {
  return (
    <Stack>
        <Stack.Screen name="sign-in" options={{ headerShown: false }} />
        <Stack.Screen name="verify-email" options={{ headerShown: false}} /> 
        <Stack.Screen name="verify-code" options={{ headerShown: false}} />
        <Stack.Screen name="set-password" options={{ headerShown: false }} />
        <Stack.Screen name="(app)" options={{ headerShown: false }} />
        <Stack.Screen name="create-profile" options={{ headerShown: false }} />
        <Stack.Screen name="create-address" options={{ headerShown: false }} />
        <Stack.Screen name="create-schedule" options={{ headerShown: false }} />
        <Stack.Screen name="create-car" options={{ headerShown: false }} />
        <Stack.Screen name="welcome" options={{ headerShown: false }} />
        <Stack.Screen name="settings" options={{ headerShown: false }} />
    </Stack>
  );
}
