const checkEnvVar = (value: string | undefined, keyName: string): string => {
  if (!value) {
    throw new Error(`Env variable ${keyName} is required`);
  }
  return value;
};

export const config = {
  API_URL: checkEnvVar(import.meta.env.VITE_API_URL, "VITE_API_URL"),
};
