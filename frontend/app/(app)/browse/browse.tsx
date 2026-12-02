import { useCallback, useState } from "react";
import { FlatList, View, StyleSheet, Text } from "react-native";
import UserCard from "../../../components/user-card";
import IconButton from "../../../components/buttons/icon-button";
import { SafeAreaView } from "react-native-safe-area-context";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { colors } from "../../../constants/colors";
import { useFocusEffect } from "expo-router";
import UserViewSelector from "../../../components/user-view-selector";
import { screenStyles } from '../../../constants/screen-styles';
import { User } from "../../../models/user";

const API_URL = process.env.EXPO_PUBLIC_API_URL;

export default function BrowseScreen() {
  const [expanded, setExpanded] = useState(false);
  
  const handleGetUsers = async () => {
    try {
      const response = await fetch(`${API_URL}/api/users`, {
        method: 'GET',
        headers: {
        'Content-Type': 'application/json',
      },
      });

      const result = await response.json();
      if (result['error']!=null){
        console.log(result['error']);
      } else {
        return result
      }
    } catch (error) {
      console.error('Error submitting data:', error);
    }
  };
  const [users, setUsers] = useState([]);

  useFocusEffect(
    useCallback(() => {
      handleGetUsers().then((result) => {
        if (result) setUsers(result);
      });
    }, [])
  );

  return (
      <GestureHandlerRootView style={{ flex: 1 }}>
        <SafeAreaView
          style={styles.sheet}
          edges={["top", "left", "right"]}
        >
          <View style={styles.sheet}>
            <View style={styles.headingContainer}>
              <Text style={styles.heading}>Browse</Text>
              <IconButton
                icon={expanded ? "contract" : "expand"}
                onPress={() => setExpanded((prev) => !prev)}
              />
            </View>
            <FlatList
              style={screenStyles.screen}
              contentContainerStyle={screenStyles.content}
              data={users}
              renderItem={({ item }) => <UserCard user={item} expanded={expanded} />}
              keyExtractor={(item : string) => item}
            />
          </View>
        </SafeAreaView>
      </GestureHandlerRootView>
  );
}
const styles = StyleSheet.create({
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
