class Hemorrhage < Formula
  desc "See what your Mac can lose, then lose it"
  homepage "{{homepage}}"
  url "{{repo}}/releases/download/v{{version}}/{{tarball}}"
  sha256 "{{sha256}}"
  license "{{license}}"

  depends_on arch: :arm64
  depends_on macos: :{{macosName}}

  def install
    bin.install "hemorrhage"
    bin.install_symlink "hemorrhage" => "hem"
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/hemorrhage --version")
    assert_match version.to_s, shell_output("#{bin}/hem --version")
  end
end
