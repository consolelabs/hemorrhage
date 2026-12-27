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
        version = "{{version}}";

        src = pkgs.fetchurl {
          url = "{{repo}}/releases/download/v{{version}}/{{tarball}}";
          hash = "{{sri}}";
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
          homepage = "{{homepage}}";
          license = pkgs.lib.getLicenseFromSpdxId "{{license}}";
          mainProgram = "hemorrhage";
          platforms = [ system ];
          sourceProvenance = [ pkgs.lib.sourceTypes.binaryNativeCode ];
        };
      };
    };
}
