export type BrowseOptions = {
  sort: '' | 'first_name' | '-first_name' | 'grad_year' | '-grad_year' | 'distance' | '-distance';
  role: '' | 'driver' | 'rider';
  gender: string;
  graduationYear: string;
};

export const defaultBrowseOptions: BrowseOptions = {
  sort: '', role: '', gender: '', graduationYear: '',
};

export function validGraduationYear(year: string) {
  return year === '' || /^\d{4}$/.test(year);
}
