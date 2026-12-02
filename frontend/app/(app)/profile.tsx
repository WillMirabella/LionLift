import {
  View,
  StyleSheet,
  Text,
  ScrollView,
  Keyboard,
} from "react-native";
import { colors } from "../../constants/colors";
import { shadowStyles } from "../../constants/shadow";
import Divider from "../../components/divider";
import LabeledText from "../../components/labeled-text";
import { SafeAreaView } from "react-native-safe-area-context";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { Carousel } from "react-native-reanimated-carousel";
import ComplexSchedule from "../../components/schedule/complex-schedule";
import { useEffect, useState } from "react";
import RevealableLabeledText from "../../components/revealable-text";
import { router } from "expo-router";
import Stepper from "../../components/stepper";
import CustomTextInput from "../../components/custom-text-input";
import { User } from "../../models/user";
import { useLocalSearchParams } from 'expo-router';
import IconButton from "../../components/buttons/icon-button";

const API_URL = process.env.EXPO_PUBLIC_API_URL;

function toProfile(user: any) {
  return {
    name: [user.firstName, user.lastName].filter(Boolean).join(" ") || "N/A",
    description: user.description || "No description available.",
    age: "20",
    gender: user.gender || "N/A",
    major: user.major || "N/A",
    gradYear: user.gradYear ? String(user.gradYear) : "N/A",
    preferredPayment: user.preferredPayment || "N/A",
    phone: user.phone || "(987) 654-3210",
    email: user.email || "placeholder@example.com",
  };
}

function handleSignOut(){
  router.replace({
    pathname: '../sign-in',
  });
}
function handleSettings() {
  router.push("../settings");
}
export default function ProfileScreen() {
  // Track the current carousel page
  const [activeIndex, setActiveIndex] = useState(0);
  // reference: https://docs.expo.dev/router/reference/url-parameters/
  //const { firstName, lastName, gender, description, gradYear, major, preferredPayment } = useLocalSearchParams<{ firstName: string, lastName: string, gender: string, description: string, gradYear: string, major: string, preferredPayment: string }>();
  const { user } = useLocalSearchParams<{ user: string }>();

  // Track profile editing mode
  const [isEditing, setIsEditing] = useState(false);

  // Profile information
  const [profile, setProfile] = useState(() => toProfile(user ? JSON.parse(user) : {}));

  // Temporary profile information while editing
  const [draftProfile, setDraftProfile] = useState(profile);

  useEffect(() => {
    let cancelled = false;

    const loadProfile = async () => {
      if (user) {
        setProfile(toProfile(JSON.parse(user)));
        setIsEditing(false);
        return;
      }

      try {
        const response = await fetch(`${API_URL}/api/users/me`);
        const result = await response.json();
        if (cancelled) return;
        if (!response.ok) {
          console.error("Error loading profile:", result.error);
          return;
        }
        setProfile(toProfile({
          ...result,
          firstName: result.first_name,
          lastName: result.last_name,
          gradYear: result.grad_year,
          preferredPayment: result.preferred_payment,
        }));
      } catch (error) {
        console.error("Error loading profile:", error);
      }
    };

    loadProfile();
    return () => {
      cancelled = true;
    };
  }, [user]);

  // Enable editing
  const startEditing = () => {
    setDraftProfile({ ...profile });
    setIsEditing(true);
  };

  // Save profile changes
  const saveProfile = () => {
    Keyboard.dismiss();
    setProfile({ ...draftProfile });
    setIsEditing(false);
  };

  // Cancel profile changes
  const cancelEditing = () => {
    Keyboard.dismiss();
    setDraftProfile({ ...profile });
    setIsEditing(false);
  };

  // Update an individual profile field
  const updateField = (
    field: keyof typeof profile,
    value: string
  ) => {
    setDraftProfile((previous) => ({
      ...previous,
      [field]: value,
    }));
  };

  // Display editable or regular profile fields
  const renderField = (
    label: string,
    field: keyof typeof profile
  ) => {
    if (isEditing) {
      return (
        <View style={styles.editableRow}>
          <Text style={{fontSize: 18, fontWeight: "700", color: colors.primary,}}>
            {label}
          </Text>
          <View style={{flex: 1}}>
            <CustomTextInput
              label= {""}
              value={draftProfile[field]}
              placeholder={`Enter ${label.toLowerCase()}`}
              onChangeText={(text) => updateField(field, text)}
              keyboardType={
                field === "phone" ? "phone-pad" : 
                field === "age" || field === "gradYear" ? "numeric" : 
                "default"
              }
              returnKeyType="done"
              onSubmitEditing={() => Keyboard.dismiss()}
            />
          </View>
        </View>
      );
    } else if (label=="Email" || label=="Phone Number"){
        return (
        <RevealableLabeledText
          label={label}
          value={profile[field]}
        />
        );
    } else{
        return (
        <LabeledText
          label={label}
          value={profile[field]}
        />
        );
    }
    
  };

  // Profile carousel cards
  const cards = [
    // Card 1: About
    <View style={styles.card}>
      <ScrollView
          style={{ flex: 1 }}
          contentContainerStyle={{ paddingBottom: 24 }}
          automaticallyAdjustKeyboardInsets={true}
          keyboardShouldPersistTaps="handled"
          keyboardDismissMode="interactive"
          showsVerticalScrollIndicator={true}
          nestedScrollEnabled
        >
        {isEditing ? (
          <View>
            <Text style={styles.heading}>About</Text>

            {/* Editable description */}
            <CustomTextInput
              label= {""}
              value={draftProfile.description}
              onChangeText={(text) =>
                updateField("description", text)
              }
              multiline
              returnKeyType="return"
              placeholder="Enter your description"
              onSubmitEditing={() => Keyboard.dismiss()}
            />
          </View>
        ) : (
          <View>
            <View style={{ flex: 1 }}>
              <Text style={styles.heading}>About</Text>

              <Text style={styles.subheading}>
                {profile.description}
              </Text>
            </View>
          </View>
        )}

        <Divider />

        {renderField("Age", "age")}
        {renderField("Gender", "gender")}
        {renderField("Major", "major")}
        {renderField("Graduation Year", "gradYear")}
        {renderField("Preferred Payment", "preferredPayment")}

        <Divider />

        {renderField("Phone Number", "phone")}
        {renderField("Email", "email")}

        </ScrollView>
    </View>,

    // Card 2: Schedule
    <View style={styles.card}>
      <View style={styles.map}>
          <ComplexSchedule />
      </View>
    </View>,

    // Card 3: Map
    <View style={styles.card}>
      <Text style={styles.heading}>Map</Text>
      <View style={styles.map}></View>
    </View>,
  ];

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaView
        style={styles.screen}
        edges={["top", "left", "right"]}
      >
          {!isEditing ? (
            <View style={{flexDirection:"row-reverse", paddingRight:24, gap:12}}>
                <IconButton
                  icon="exit"
                  onPress={handleSignOut}
                />
                <IconButton
                  icon="settings"
                  onPress={handleSettings}
                />
                <IconButton
                  icon={"pencil"}
                  onPress={startEditing}
                />
            </View>
          ):(
            <View style={{flexDirection:"row-reverse", paddingRight:24, gap:12 }}>
              <IconButton
                icon={"checkmark"}
                onPress={saveProfile}
              />
              <IconButton
                icon={"close"}
                onPress={cancelEditing}
              />
            </View>
          )}
        {/* Profile Header */}
        <View
          style={{
            flexDirection: "row",
            alignItems: "center",
            marginBottom: 24,
            marginHorizontal: 24,
          }}
        >
          {/* Profile Picture */}
          <View style={styles.profilePictureContainer}>
            <View style={styles.profilePicture} />
          </View>

          {/* Editable Profile Name */}
          {isEditing ? (
            <View style={{flex: 1}}>
              <CustomTextInput
                label=""
                value={draftProfile.name}
                onChangeText={(text) =>
                  updateField("name", text)
                }
                placeholder="Enter name"
                returnKeyType="done"
                onSubmitEditing={() => Keyboard.dismiss()}
              />
            </View>
          ) : (
            <Text style={[styles.heading, { flex: 1 }]}>
              {profile.name}
            </Text>
          )}
        </View>
        <Stepper
          step={activeIndex+1}
          steps={3}
          dontFillPrevious={true}
        />
        {/* Carousel */}
        <Carousel
          data={cards}
          style={{ flex: 1}}
          onSnapToItem={(index) => {
            Keyboard.dismiss();
            setActiveIndex(index);
          }}
          renderItem={({ item }) => (
            <View style={{ flex: 1 }}>
              {item}
            </View>
          )}
        />
      </SafeAreaView>
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: colors.background,
  },

  profilePictureContainer: {
    position: "relative",
    width: 100,
    height: 100,
    marginRight: 16,
  },

  profilePicture: {
    width: 100,
    height: 100,
    borderRadius: 50,
    backgroundColor: colors.border,
  },

  heading: {
    fontSize: 24,
    fontWeight: "700",
    color: colors.primary,
  },

  subheading: {
    fontSize: 18,
    fontWeight: "500",
    color: colors.secondary,
  },

  card: {
    backgroundColor: colors.background,
    padding: 16,
    margin: 24,
    marginBottom: 56 + 24,
    borderRadius: 24,
    flex: 1,
    justifyContent: "space-between",
    ...shadowStyles,
  },

  map: {
    borderRadius: 8,
    flex: 1,
    marginTop: 24,
    backgroundColor: colors.border,
  },

  editableRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
});
