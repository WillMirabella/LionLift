import { Stack } from 'expo-router';

export default function Root() {
  return (
    <Stack>
        <Stack.Screen name="user-profile" options={{ headerShown: false }} />
        <Stack.Screen name="browse" options={{ headerShown: false }} />
    </Stack>
  );
}
