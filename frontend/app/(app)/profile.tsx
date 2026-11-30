
import { useState } from "react";
import {
  View,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  ScrollView,
  Keyboard,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { colors } from "../../constants/colors";
import { shadowStyles } from "../../constants/shadow";
import BigButton from "../../components/buttons/big-button";
import Divider from "../../components/divider";
import LabeledText from "../../components/labeled-text";
import { SafeAreaView } from "react-native-safe-area-context";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { Carousel } from "react-native-reanimated-carousel";
import ComplexSchedule from "../../components/schedule/complex-schedule";

export default function ProfileScreen() {
  // Track the current carousel page
  const [activeIndex, setActiveIndex] = useState(0);

  // Track profile editing mode
  const [isEditing, setIsEditing] = useState(false);

  // Profile information
  const [profile, setProfile] = useState({
    name: "Placeholder Name",
    description:
      "Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
    age: "20",
    gender: "Male",
    major: "Computer Science",
    gradYear: "2028",
    preferredPayment: "Venmo",
    phone: "",
    address: "",
  });

  // Temporary profile information while editing
  const [draftProfile, setDraftProfile] = useState(profile);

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
          <Text style={styles.fieldLabel}>
            {label}
          </Text>

          <TextInput
            style={styles.fieldInput}
            value={draftProfile[field]}
            placeholder={`Enter ${label.toLowerCase()}`}
            placeholderTextColor={colors.secondary}
            onChangeText={(text) =>
              updateField(field, text)
            }
            keyboardType={
              field === "phone"
                ? "phone-pad"
                : field === "age" || field === "gradYear"
                ? "number-pad"
                : "default"
            }
            onSubmitEditing={() => Keyboard.dismiss()}
            accessibilityLabel={label}
          />
        </View>
      );
    }

    return (
      <LabeledText
        label={label}
        value={profile[field]}
      />
    );
  };

  // Profile carousel cards
  const cards = [
    // Card 1: About
    <View style={styles.card}>
      {isEditing ? (
        <ScrollView
          style={{ flex: 1 }}
          contentContainerStyle={{ paddingBottom: 24 }}
          automaticallyAdjustKeyboardInsets={true}
          keyboardShouldPersistTaps="handled"
          keyboardDismissMode="interactive"
          showsVerticalScrollIndicator={true}
          nestedScrollEnabled
        >
          <Text style={styles.heading}>About</Text>

          {/* Editable description */}
          <TextInput
            style={styles.descriptionInput}
            value={draftProfile.description}
            onChangeText={(text) =>
              updateField("description", text)
            }
            multiline
            placeholder="Enter your description"
            accessibilityLabel="About description"
          />

          <Divider />

          {/* Editable personal information */}
          {renderField("Age", "age")}
          {renderField("Gender", "gender")}
          {renderField("Major", "major")}
          {renderField("Graduation Year", "gradYear")}
          {renderField("Preferred Payment", "preferredPayment")}

          <Divider />

          {/* Additional editable information */}
          {renderField("Phone Number", "phone")}
          {renderField("Address", "address")}
        </ScrollView>
      ) : (
        <>
          <View style={{ flex: 1 }}>
            <Text style={styles.heading}>About</Text>

            <Text style={styles.subheading}>
              {profile.description}
            </Text>
          </View>

          <Divider />

          <View style={{ flex: 1 }}>
            {renderField("Age", "age")}
            {renderField("Gender", "gender")}
            {renderField("Major", "major")}
            {renderField("Graduation Year", "gradYear")}
            {renderField("Preferred Payment", "preferredPayment")}
          </View>
        </>
      )}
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
        {/* Profile Header */}
        <View
          style={{
            flexDirection: "row",
            alignItems: "center",
            margin: 24,
          }}
        >
          {/* Profile Picture */}
          <View style={styles.profilePictureContainer}>
            <View style={styles.profilePicture} />

            {/* Edit Profile Pencil Button */}
            {!isEditing && (
              <TouchableOpacity
                style={styles.editIcon}
                onPress={startEditing}
                accessibilityLabel="Edit profile"
                accessibilityRole="button"
              >
                <Ionicons
                  name="pencil"
                  size={18}
                  color={colors.primary}
                />
              </TouchableOpacity>
            )}
          </View>

          {/* Editable Profile Name */}
          {isEditing ? (
            <TextInput
              style={styles.nameInput}
              value={draftProfile.name}
              onChangeText={(text) =>
                updateField("name", text)
              }
              placeholder="Enter name"
              onSubmitEditing={() => Keyboard.dismiss()}
              accessibilityLabel="Profile name"
            />
          ) : (
            <Text style={[styles.heading, { flex: 1 }]}>
              {profile.name}
            </Text>
          )}
        </View>

        {/* Carousel Stepper - TOP */}
        <View style={styles.stepperContainer}>
          {cards.map((_, index) => (
            <View
              key={index}
              style={[
                styles.stepperDot,
                index === activeIndex && styles.activeDot,
              ]}
            />
          ))}
        </View>

        {/* Carousel */}
        <Carousel
          data={cards}
          style={{ flex: 1 }}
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

        {/* Save and Cancel Buttons */}
        {isEditing ? (
          <View style={styles.editButtons}>
            <TouchableOpacity
              style={styles.cancelButton}
              onPress={cancelEditing}
            >
              <Text style={styles.cancelText}>
                Cancel
              </Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={styles.saveButton}
              onPress={saveProfile}
            >
              <Text style={styles.saveText}>
                Save
              </Text>
            </TouchableOpacity>
          </View>
        ) : (
          /* Contact Button */
          <View
            style={{
              marginHorizontal: 24,
              marginBottom: 16,
            }}
          >
            <BigButton
              text="Contact"
              onPress={() => {}}
            />
          </View>
        )}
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
    borderWidth: 0,
    borderColor: colors.secondary,
    padding: 16,
    margin: 24,
    borderRadius: 24,
    marginVertical: 16,
    marginBottom: 56 + 16,
    flex: 1,
    justifyContent: "space-between",
    ...shadowStyles,
  },

  map: {
    borderRadius: 8,
    flex: 1,
    marginTop: 16,
    backgroundColor: colors.border,
  },

  // Carousel Stepper Styles
  stepperContainer: {
    flexDirection: "row",
    justifyContent: "center",
    alignItems: "center",
    marginBottom: 12,
    gap: 6,
  },

  stepperDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
    backgroundColor: colors.background,
    borderWidth: 1.5,
    borderColor: colors.primary,
  },

  activeDot: {
    backgroundColor: colors.primary,
  },

  // Profile Editing Styles
  editIcon: {
    position: "absolute",
    bottom: 0,
    right: 0,
    width: 34,
    height: 34,
    borderRadius: 17,
    backgroundColor: "#FFFFFF",
    justifyContent: "center",
    alignItems: "center",
    shadowColor: "#000",
    shadowOffset: {
      width: 0,
      height: 2,
    },
    shadowOpacity: 0.15,
    shadowRadius: 3,
    elevation: 3,
  },

  nameInput: {
    flex: 1,
    fontSize: 20,
    fontWeight: "700",
    color: colors.primary,
    borderBottomWidth: 1,
    borderColor: colors.border,
    paddingVertical: 6,
  },

  editableRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginVertical: 6,
    gap: 8,
  },

  fieldLabel: {
    flex: 1,
    fontSize: 14,
    fontWeight: "600",
    color: colors.primary,
  },

  fieldInput: {
    width: "52%",
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 6,
    padding: 8,
    color: colors.secondary,
    fontSize: 14,
  },

  descriptionInput: {
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: 8,
    padding: 10,
    marginVertical: 12,
    color: colors.secondary,
    fontSize: 16,
    minHeight: 100,
    textAlignVertical: "top",
  },

  editButtons: {
    flexDirection: "row",
    gap: 12,
    marginHorizontal: 24,
    marginBottom: 16,
  },

  saveButton: {
    flex: 1,
    backgroundColor: colors.primary,
    padding: 14,
    borderRadius: 8,
    alignItems: "center",
  },

  cancelButton: {
    flex: 1,
    borderWidth: 1,
    borderColor: colors.primary,
    padding: 14,
    borderRadius: 8,
    alignItems: "center",
  },

  saveText: {
    color: "#FFFFFF",
    fontWeight: "600",
    fontSize: 16,
  },

  cancelText: {
    color: colors.primary,
    fontWeight: "600",
    fontSize: 16,
  },
});
