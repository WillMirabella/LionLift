import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Pressable, FlatList, View, StyleSheet, Text, TextInput } from "react-native";
import Ionicons from '@expo/vector-icons/Ionicons';
import UserCard from "../../../components/user-card";
import UserViewSelector from "../../../components/user-view-selector";
import { SafeAreaView } from "react-native-safe-area-context";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { colors } from "../../../constants/colors";
import { useFocusEffect } from "expo-router";
import { screenStyles } from '../../../constants/screen-styles';
import { defaultBrowseOptions, MAX_SEARCH_LENGTH } from "../../../services/browse-options";
import { fetchBrowseUsers, fetchBrowseSelf, sortByMilesAway, type BrowseUser } from "../../../services/browse-users";
import { getMilesAway } from "../../../services/user-service";

export default function BrowseScreen() {
  const [expanded, setExpanded] = useState(false);
  const [users, setUsers] = useState<BrowseUser[]>([]);
  const [milesAway, setMilesAway] = useState<Record<number, number | null>>({});

  const [options, setOptions] = useState(defaultBrowseOptions);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [retry, setRetry] = useState(0);

  // What's typed in the search box, and the same text once typing pauses.
  // Searching only after a pause sends one request per search instead of one
  // per letter; a newer search cancels the one before it (see the abort below).
  const [search, setSearch] = useState('');
  const [searchName, setSearchName] = useState('');
  useEffect(() => {
    const timer = setTimeout(() => setSearchName(search.trim()), 300);
    return () => clearTimeout(timer);
  }, [search]);

  useFocusEffect(useCallback(() => {
    const controller = new AbortController();
    const { signal } = controller;
    setLoading(true);
    setError('');
    setNotice('');
    setUsers([]);
    setMilesAway({});
    async function loadData() {
      try {
        const [results, self] = await Promise.all([
          fetchBrowseUsers({ ...options, name: searchName }, signal), fetchBrowseSelf(signal),
        ]);
        signal.throwIfAborted();
        const hasLocation = self.latitude != null && self.longitude != null &&
          Number.isFinite(self.latitude) && Number.isFinite(self.longitude);
        const entries = await Promise.all(results.map(async user => [user.id, hasLocation ?
          await getMilesAway(self.latitude!, self.longitude!, user.latitude ?? null, user.longitude ?? null, signal) : null] as const));
        signal.throwIfAborted();
        const distances = Object.fromEntries(entries);
        setMilesAway(distances);
        setUsers(sortByMilesAway(results, distances, options.sort));
        if (options.sort.includes('distance')) {
          if (!hasLocation) setNotice('Distance sorting is unavailable until your profile has a valid location.');
          else if (entries.some(([, miles]) => miles == null)) setNotice('Users with unavailable distances appear last.');
        }
      } catch (error) {
        if (!signal.aborted) setError(error instanceof Error ? error.message : 'Could not load users.');
      } finally {
        if (!signal.aborted) setLoading(false);
      }
    }
    loadData();
    return () => controller.abort();
  }, [options, searchName, retry]));

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaView
        style={styles.sheet}
        edges={["top", "left", "right"]}
      >
        <View style={styles.sheet}>
          <View style={styles.headingContainer}>
            <Text style={styles.heading}>Browse</Text>
            <UserViewSelector options={options} onChange={setOptions}
              expanded={expanded} onViewChange={setExpanded} />
          </View>
          <View style={styles.searchBox}>
            <Ionicons name="search" size={18} color={colors.secondary} />
            <TextInput
              style={styles.searchInput}
              placeholder="Search by name"
              value={search}
              onChangeText={setSearch}
              maxLength={MAX_SEARCH_LENGTH}
              autoCapitalize="words"
              autoCorrect={false}
              returnKeyType="search"
              onSubmitEditing={() => setSearchName(search.trim())}
              accessibilityLabel="Search by name"
            />
            {search.length > 0 && (
              <Pressable accessibilityRole="button" accessibilityLabel="Clear search" hitSlop={10}
                onPress={() => { setSearch(''); setSearchName(''); }}>
                <Ionicons name="close-circle" size={18} color={colors.secondary} />
              </Pressable>
            )}
          </View>
          <FlatList
            style={screenStyles.screen}
            contentContainerStyle={screenStyles.content}
            data={users}
            renderItem={({ item }) => <UserCard user={item} expanded={expanded} milesAway={milesAway[item["id"]]} />}
            keyExtractor={item => String(item.id)}
            extraData={expanded}
            ListHeaderComponent={notice ? <Text style={styles.message}>{notice}</Text> : undefined}
            ListEmptyComponent={<View style={styles.messageBox}>
              {loading ? <><ActivityIndicator accessibilityLabel="Loading users" /><Text>Loading users…</Text></> : error ? <>
                <Text accessibilityRole="alert">{error}</Text>
                <Pressable accessibilityRole="button" onPress={() => setRetry(value => value + 1)} style={styles.retry}>
                  <Text>Try again</Text>
                </Pressable>
              </> : <Text>{searchName
                ? `No one named "${searchName}" matches. Check the spelling or your filters.`
                : 'No users found. Try changing or resetting your filters.'}</Text>}
            </View>}
          />
        </View>
      </SafeAreaView>
    </GestureHandlerRootView>
  );
}
const styles = StyleSheet.create({
  messageBox: { alignItems: 'center', gap: 12, paddingVertical: 24 },
  message: { color: colors.secondary, paddingVertical: 12 },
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
  searchBox: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    marginHorizontal: 24,
    marginBottom: 8,
    paddingHorizontal: 12,
    minHeight: 44,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: `${colors.secondary}55`,
  },
  searchInput: {
    flex: 1,
    fontSize: 16,
    paddingVertical: 8,
    color: colors.primary,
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
