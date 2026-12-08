export type BrowseOptions = {
  sort: '' | 'first_name' | '-first_name' | 'grad_year' | '-grad_year' | 'distance' | '-distance';
  role: '' | 'driver' | 'rider';
  gender: string;
  graduationYear: string;
  // Text from the search box, matched against first and last names. Kept
  // apart from the filter menu, so Reset there doesn't clear a search.
  name?: string;
};

// Longest search the box accepts; names are at most 100 characters each
export const MAX_SEARCH_LENGTH = 100;

export const defaultBrowseOptions: BrowseOptions = {
  sort: '', role: '', gender: '', graduationYear: '',
};

export function validGraduationYear(year: string) {
  return year === '' || /^\d{4}$/.test(year);
}
