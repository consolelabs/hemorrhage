{
  description = "See what your Mac can lose, then lose it";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs =
    { nixpkgs, ... }:
    let
      system = "aarch64-darwin";
      pkgs = nixpkgs.legacyPackages.${system};
    in
    {
      packages.${system}.default = pkgs.stdenvNoCC.mkDerivation {
        pname = "hemorrhage";
        version = "0.1.2";

        src = pkgs.fetchurl {
          url = "https://github.com/consolelabs/hemorrhage/releases/download/v0.1.2/hemorrhage-macos-arm64.tar.gz";
          hash = "sha256-mwfYkM5Uqxhd09t7Zo3/I/9TK5SAoEI2KSO0am7dyWY=";
        };
        sourceRoot = ".";

        dontConfigure = true;
        dontBuild = true;
        dontFixup = true;

        installPhase = ''
          runHook preInstall
          install -Dm755 hemorrhage $out/bin/hemorrhage
          ln -s hemorrhage $out/bin/hem
          runHook postInstall
        '';

        meta = {
          description = "See what your Mac can lose, then lose it";
          homepage = "https://hemorrhage.console.so/";
          license = pkgs.lib.getLicenseFromSpdxId "GPL-3.0-only";
          mainProgram = "hemorrhage";
          platforms = [ system ];
          sourceProvenance = [ pkgs.lib.sourceTypes.binaryNativeCode ];
        };
      };
    };
}
