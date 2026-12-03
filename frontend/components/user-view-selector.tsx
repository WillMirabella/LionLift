import Ionicons from '@expo/vector-icons/Ionicons';
import { useState } from 'react';
import { Modal, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { colors } from '../constants/colors';
import { shadowStyles } from '../constants/shadow';

import type { BrowseOptions } from '../services/browse-options';
import { defaultBrowseOptions, validGraduationYear } from '../services/browse-options';

const sortOptions: { value: BrowseOptions['sort']; label: string }[] = [
  { value: '', label: 'Default order' },
  { value: 'distance', label: 'Distance: nearest first' },
  { value: '-distance', label: 'Distance: farthest first' },
  { value: 'first_name', label: 'First name: A–Z' },
  { value: '-first_name', label: 'First name: Z–A' },
  { value: 'grad_year', label: 'Graduation year: earliest first' },
  { value: '-grad_year', label: 'Graduation year: latest first' },
];
const roleOptions: { value: BrowseOptions['role']; label: string }[] = [
  { value: '', label: 'Everyone' },
  { value: 'driver', label: 'Drivers' },
  { value: 'rider', label: 'Riders' },
];

type Props = {
  options: BrowseOptions;
  onChange: (options: BrowseOptions) => void;
  expanded: boolean;
  onViewChange: (expanded: boolean) => void;
};

export default function UserViewSelector({ options, onChange, expanded, onViewChange }: Props) {
  const [open, setOpen] = useState(false);
  const insets = useSafeAreaInsets();
  const [year, setYear] = useState(options.graduationYear);
  const yearIsValid = validGraduationYear(year);

  function openMenu() {
    setYear(options.graduationYear);
    setOpen(true);
  }

  function resetOptions() {
    setYear('');
    onChange(defaultBrowseOptions);
  }

  return (
    <>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Filter and sort users"
        accessibilityState={{ expanded: open }}
        onPress={openMenu}
        style={styles.headerButton}
      >
        <Ionicons name="options-outline" size={24} color={colors.primary} />
      </Pressable>
      <Modal transparent visible={open} animationType="fade" onRequestClose={() => setOpen(false)}>
        <View style={[styles.overlay, { paddingBottom: insets.bottom + 12 }]}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Dismiss filters and sorting"
            onPress={() => setOpen(false)}
            style={StyleSheet.absoluteFill}
          />
          <View
            accessibilityViewIsModal
            style={[styles.menu, { marginTop: insets.top + 56, marginRight: insets.right + 12 }]}
          >
            <ScrollView keyboardShouldPersistTaps="handled">
            <Text accessibilityRole="header" style={styles.sectionTitle}>View</Text>
            {[false, true].map(value => (
              <Pressable key={String(value)} accessibilityRole="button"
                accessibilityState={{ selected: expanded === value }}
                onPress={() => onViewChange(value)}
                style={[styles.option, expanded === value && styles.selectedOption]}>
                <Text style={styles.label}>{value ? 'Expanded' : 'Compact'}</Text>
                {expanded === value && <Ionicons name="checkmark" size={20} color={colors.primary} />}
              </Pressable>
            ))}
            <Text accessibilityRole="header" style={[styles.sectionTitle, styles.sectionSpacing]}>Sort</Text>
            {sortOptions.map(option => (
              <Pressable key={option.value} accessibilityRole="button"
                accessibilityState={{ selected: options.sort === option.value }}
                onPress={() => onChange({ ...options, sort: option.value })}
                style={[styles.option, options.sort === option.value && styles.selectedOption]}>
                <Text style={styles.label}>{option.label}</Text>
                {options.sort === option.value && <Ionicons name="checkmark" size={20} color={colors.primary} />}
              </Pressable>
            ))}
            <Text accessibilityRole="header" style={[styles.sectionTitle, styles.sectionSpacing]}>Filter</Text>
            {roleOptions.map(option => (
              <Pressable key={option.value} accessibilityRole="button"
                accessibilityState={{ selected: options.role === option.value }}
                onPress={() => onChange({ ...options, role: option.value })}
                style={[styles.option, options.role === option.value && styles.selectedOption]}>
                <Text style={styles.label}>{option.label}</Text>
                {options.role === option.value && <Ionicons name="checkmark" size={20} color={colors.primary} />}
              </Pressable>
            ))}
            <Text style={[styles.sectionTitle, styles.sectionSpacing]}>Gender</Text>
            <TextInput accessibilityLabel="Gender" placeholder="Any gender"
              placeholderTextColor={colors.secondary} value={options.gender}
              onChangeText={gender => onChange({ ...options, gender })}
              style={styles.yearInput} />
            <Text style={[styles.sectionTitle, styles.sectionSpacing]}>Graduation year</Text>
            <TextInput accessibilityLabel="Graduation year" placeholder="Any year"
              placeholderTextColor={colors.secondary} keyboardType="number-pad" maxLength={4}
              value={year}
              onChangeText={graduationYear => {
                setYear(graduationYear);
                if (validGraduationYear(graduationYear)) onChange({ ...options, graduationYear });
              }}
              style={styles.yearInput} />
            {!yearIsValid && <Text accessibilityRole="alert" style={styles.note}>Enter four digits or clear the field. The last valid year stays applied.</Text>}
            <Text style={styles.note}>Selections update the list immediately.</Text>
            </ScrollView>
            <View style={styles.actions}>
              <Pressable accessibilityRole="button" onPress={resetOptions} style={styles.action}>
                <Text style={styles.label}>Reset</Text>
              </Pressable>
            </View>
          </View>
        </View>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  headerButton: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  overlay: { flex: 1, backgroundColor: '#00000033', alignItems: 'flex-end' },
  menu: { width: 300, maxWidth: '90%', flexShrink: 1, padding: 12, borderRadius: 12, backgroundColor: colors.background,
    ...shadowStyles },
  sectionTitle: { color: colors.secondary, marginBottom: 12, fontWeight: '600' },
  option: { flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 44, padding: 10, borderRadius: 6 },
  label: { flex: 1, color: colors.primary, fontSize: 16 },
  sectionSpacing: { marginTop: 16 },
  yearInput: { minHeight: 44, padding: 10, borderWidth: 1, borderColor: colors.border,
    borderRadius: 6, color: colors.primary, fontSize: 16 },
  note: { color: colors.secondary, fontSize: 13, marginTop: 12 },
  actions: { flexDirection: 'row', gap: 12, marginTop: 12 },
  action: { flex: 1, minHeight: 44, padding: 10, borderRadius: 6, alignItems: 'center' },
  selectedOption: { backgroundColor: `${colors.accent}33` },
});
