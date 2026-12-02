import { Config } from "@remotion/cli/config";
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(95);
Config.setConcurrency(2);              // мало RAM на локальной машине
Config.setPublicDir("./public");
if (process.env.CHROME_PATH) Config.setBrowserExecutable(process.env.CHROME_PATH);
