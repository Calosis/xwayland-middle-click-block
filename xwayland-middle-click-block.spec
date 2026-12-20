Name:           xwayland-middle-click-block
Version:        %{app_version}
Release:        1%{?dist}
Summary:        Suppress PRIMARY selection paste in XWayland applications
License:        LicenseRef-All-Rights-Reserved
URL:            https://github.com/Calosis/xwayland-middle-click-block
Source0:        %{name}-%{version}.tar.gz
BuildRequires:  cargo
BuildRequires:  rust >= 1.77
BuildRequires:  gcc
Requires:       libX11
Requires:       libXfixes
Requires:       systemd
Suggests:       python3 >= 3.9

# Cargo strips the release binary.
%global debug_package %{nil}

%description
Clear the X11 PRIMARY selection while preserving middle-button actions.
Each desktop user can enable the included systemd user service.

%prep
%setup -q

%build
cargo build --release --locked --offline

%check
cargo test --locked --offline

%install
install -Dm755 target/release/%{name} %{buildroot}%{_bindir}/%{name}
unit=%{buildroot}%{_prefix}/lib/systemd/user/%{name}.service
install -Dm644 %{name}.service "$unit"
sed -i 's|^ExecStart=.*|ExecStart=%{_bindir}/%{name}|' "$unit"

%files
%doc README.md
%{_bindir}/%{name}
%{_prefix}/lib/systemd/user/%{name}.service
