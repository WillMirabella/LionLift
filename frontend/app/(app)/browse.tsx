import { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, FlatList, View, StyleSheet, Text } from "react-native";
import UserCard from "../../components/user-card";
import IconButton from "../../components/buttons/icon-button";
import { SafeAreaView } from "react-native-safe-area-context";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { colors } from "../../constants/colors";
import UserViewSelector from "../../components/user-view-selector";
import { screenStyles } from '../../constants/screen-styles';
import { defaultBrowseOptions } from "../../services/browse-options";
import { fetchBrowseUsers, type BrowseUser } from "../../services/browse-users";


export default function BrowseScreen() {
  const [expanded, setExpanded] = useState(false);
  
  const [options, setOptions] = useState(defaultBrowseOptions);
  const [users, setUsers] = useState<BrowseUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [request, setRequest] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError('');
    setUsers([]);
    fetchBrowseUsers(options, controller.signal)
      .then(results => {
        if (!controller.signal.aborted) setUsers(results);
      })
      .catch(error => {
        if (!controller.signal.aborted) {
          setError(error instanceof Error ? error.message : 'Could not load users. Please try again.');
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [options, request]);

  return (
      <GestureHandlerRootView style={{ flex: 1 }}>
        <SafeAreaView
          style={styles.sheet}
          edges={["top", "left", "right"]}
        >
          <View style={styles.sheet}>
            <View style={styles.headingContainer}>
              <Text style={styles.heading}>Browse</Text>
              <View style={styles.controls}>
                <UserViewSelector options={options}
                  onApply={value => { setOptions(value); setRequest(count => count + 1); }} />
                <IconButton
                  icon={expanded ? "contract" : "expand"}
                  onPress={() => setExpanded((prev) => !prev)}
                />
              </View>
            </View>
            <FlatList
              style={screenStyles.screen}
              contentContainerStyle={screenStyles.content}
              data={users}
              renderItem={({ item }) => <UserCard user={item} expanded={expanded} />}
              keyExtractor={item => String(item.id)}
              ListEmptyComponent={
                <View style={styles.message}>
                  {loading ? <>
                    <ActivityIndicator accessibilityLabel="Loading users" color={colors.primary} />
                    <Text style={styles.text}>Loading users…</Text>
                  </> : error ? <>
                    <Text accessibilityRole="alert" style={styles.text}>{error}</Text>
                    <Pressable accessibilityRole="button" onPress={() => setRequest(count => count + 1)} style={styles.retry}>
                      <Text style={styles.text}>Try again</Text>
                    </Pressable>
                  </> : <Text style={styles.text}>No users found. Try changing or resetting your filters.</Text>}
                </View>
              }
            />
          </View>
        </SafeAreaView>
      </GestureHandlerRootView>
  );
}
const styles = StyleSheet.create({
  controls: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  message: { alignItems: 'center', gap: 12, paddingVertical: 24 },
  text: { color: colors.primary, fontSize: 16 },
  retry: { minHeight: 44, padding: 12, borderRadius: 6, backgroundColor: `${colors.accent}33` },
  sheet: {
    flex: 4,
    backgroundColor: colors.background,
    overflow: 'hidden',
  },
   headingContainer: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 24,
    marginTop: 24,
    marginBottom: 12,
  },
  cardContainer: {
    paddingHorizontal:24
  },
  heading: {
    color: colors.primary,
    fontSize: 32,
    fontWeight: "bold"
  },
});
